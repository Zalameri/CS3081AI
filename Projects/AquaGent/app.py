import os, json, hashlib, secrets, hmac, time
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request, Response, Depends
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, MetaData, Table, Column, String, Text, select, insert, update, delete
from pydantic import BaseModel, Field
from typing import Literal
from src.model import Inputs, METHODS, ENERGY_RATE_KWH, predicted_water_liters
from src.decision import evaluate
from src.csp import failed_constraints
from src.uncertainty import fog_posterior
ROLES={'operator':'Plant Operator','engineer':'Site Engineer','technician':'Maintenance Technician','admin':'System Administrator','manager':'Site Manager / Water Customer'}
UC={'operator':[1,2,3,4,5],'engineer':[1,6,7],'technician':[1,8],'admin':[1,9],'manager':[1,7,10]}
from storage import engine, meta, tables, projection
from src.strategies import forecast
from services import call, plan_compute, source_snapshot
def now(): return datetime.now(timezone.utc).isoformat()
def day(): return datetime.now(ZoneInfo('Asia/Riyadh')).date().isoformat()
def uid(): return secrets.token_hex(12)
def get(c,t,k):
 r=c.execute(select(tables[t].c.payload).where(tables[t].c.id==k)).first(); return json.loads(r[0]) if r else None
def rows(c,t): return [json.loads(x[0]) for x in c.execute(select(tables[t].c.payload))]
def put(c,t,k,v):
 v={'id':k,**v}; payload=json.dumps(v,allow_nan=False); q=tables[t]; values={"payload":payload,**projection(t,v)}; r=c.execute(update(q).where(q.c.id==k).values(**values));
 if not r.rowcount: c.execute(insert(q).values(id=k,**values))
 return v
def add(c,t,v): return put(c,t,uid(),v)
def pw(password,salt=None):
 salt=salt or secrets.token_hex(16); return salt+':'+hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),210000).hex()
def audit(c,u,action): add(c,'audit_logs',{'actor':u,'action':action,'occurred_at':now()})
def public(u): return {k:v for k,v in u.items() if k!='password'}
def seed():
 with engine.begin() as c:
  if get(c,'security_settings','policy'): return
  put(c,'security_settings','policy',{'session_minutes':60})
  for r,label in ROLES.items():
   put(c,'roles',r,{'name':label}); put(c,'users',r,{'email':r+'@aquagent.demo','name':label,'role':r,'active':True,'password':pw(os.getenv('DEMO_PASSWORD','AquaDemo!2026'))})
  for k,name,kind,value,unit in [('fog','Fog collector','equipment',1,'status'),('mof','MOF bed','equipment',1,'status'),('tank','Tank level','sensor',42,'%'),('battery','Battery energy','sensor',5,'kWh'),('fog_sensor','Fog observation','sensor',1,'boolean'),('wind','Wind speed','sensor',2,'m/s')]:
   put(c,'devices',k,{'name':name,'kind':kind,'active':True}); put(c,'telemetry',k,{'device':k,'value':value,'unit':unit,'time':now(),'status':'Online'})
  put(c,'weather_readings','latest',{'temperature':28,'humidity':78,'time':now(),'source':'Weather Data Source (simulated)'})
  for i in range(7):
   d=(datetime.fromisoformat(day())-timedelta(days=i)).date().isoformat(); put(c,'water_production',d,{'day':d,'liters':round(8.2+i*.4,2)}); put(c,'demand_targets',d,{'day':d,'liters':10,'approved':True}); put(c,'energy_readings',d,{'day':d,'kwh':round(2+i*.1,2)})
  add(c,'water_quality_samples',{'parameter':'pH','value':7.1,'unit':'pH','time':now(),'status':'Recorded • unverified for potable use'})
  add(c,'water_quality_samples',{'parameter':'TDS','value':112,'unit':'mg/L','time':now(),'status':'Recorded • unverified for potable use'})
seed()
app=FastAPI(title='AquaGent API')
def fail(code,msg): raise HTTPException(code,msg)
def auth(request:Request):
 token=request.cookies.get('aq_session'); key=hashlib.sha256(token.encode()).hexdigest() if token else ''
 with engine.begin() as c:
  s=get(c,'sessions',key); policy=get(c,'security_settings','policy'); u=get(c,'users',s['user']) if s else None
  if not u or not u['active'] or time.time()-s['created']>policy['session_minutes']*60: fail(401,'Sign in required')
  return public(u)
def allowed(*roles):
 def check(u=Depends(auth)):
  if u['role'] not in roles: fail(403,'Permission denied')
  return u
 return check
class Login(BaseModel): email:str; password:str
@app.post('/api/login')
def login(b:Login,response:Response):
 with engine.begin() as c:
  u=next((x for x in rows(c,'users') if x['email'].lower()==b.email.lower()),None)
  if not u or not u['active'] or not hmac.compare_digest(u['password'],pw(b.password,u['password'].split(':')[0])): fail(401,'Invalid or inactive credentials')
  token=secrets.token_urlsafe(32); put(c,'sessions',hashlib.sha256(token.encode()).hexdigest(),{'user':u['id'],'created':time.time()}); audit(c,u['id'],'login'); response.set_cookie('aq_session',token,httponly=True,samesite='strict',secure=os.getenv('COOKIE_SECURE')=='1'); return public(u)
@app.post('/api/logout')
def logout(request:Request,response:Response):
 with engine.begin() as c:
  token=request.cookies.get('aq_session');
  if token: c.execute(delete(tables['sessions']).where(tables['sessions'].c.id==hashlib.sha256(token.encode()).hexdigest()))
 response.delete_cookie('aq_session'); return {'ok':True}
@app.get('/api/me')
def me(u=Depends(auth)): return {**u,'role_name':ROLES[u['role']],'use_cases':UC[u['role']]}
def fresh(x): return bool(x and x.get('valid',True) and x.get('time') and (datetime.now(timezone.utc)-datetime.fromisoformat(x['time'])).total_seconds() < 900)
def record(c,t,k,v):
 old=get(c,t,k)
 if old: add(c,t,{**{x:y for x,y in old.items() if x!='id'},'archived':True})
 return put(c,t,k,{**v,'archived':False})
def local_date(ts): return datetime.fromisoformat(ts).astimezone(ZoneInfo('Asia/Riyadh')).date().isoformat()
def readings(c):
 return [{**d,'reading':(r if fresh(r:=get(c,'telemetry',d['id'])) and d['active'] else None)} for d in rows(c,'devices')]
@app.get('/api/monitor')
def monitor(u=Depends(allowed('operator','engineer','technician'))):
 with engine.begin() as c:
  w=get(c,'weather_readings','latest'); return {'weather':w if fresh(w) else None,'devices':readings(c)}
class Scenario(BaseModel):
 mode:Literal['normal','threshold','missing','offline']
 temperature:float=Field(default=28,ge=-30,le=65)
 humidity:float=Field(default=78,ge=0,le=100)
 tank:float=Field(default=42,ge=0,le=100)
 energy:float=Field(default=5,ge=0,le=1000)
 wind:float=Field(default=2,ge=0,le=30)
 fog:Literal[0,1]|None=1
class EventBus:
 def __init__(self): self.observers=[]
 def subscribe(self,fn): self.observers.append(fn)
 def publish(self,event):
  for fn in self.observers:
   try: fn(event)
   except Exception: pass
bus=EventBus()
recent_notifications=[]
def notify(e):
 recent_notifications.append({'id':e['id'],'severity':e['severity']}); del recent_notifications[:-100]
def track_service_impact(e):
 if e['service_impact']: service_notifications.append(e['id']); del service_notifications[:-100]
service_notifications=[]
bus.subscribe(notify); bus.subscribe(track_service_impact)
def alert(c,device,kind):
 old=next((a for a in rows(c,'alarms') if a['device']==device and a['kind']==kind and a['status']=='Active'),None)
 if old:return old
 key=device+'-'+kind+'-'+uid()
 e=put(c,'alarms',key,{'device':device,'kind':kind,'severity':'High','occurred_at':now(),'status':'Active','service_impact':True}); add(c,'diagnostic_logs',{'device':device,'message':kind,'occurred_at':now()}); bus.publish(e); return e
@app.post('/api/simulation')
def simulation(b:Scenario,u=Depends(allowed('operator'))):
 try: snapshot=call('GATEWAY_URL','/snapshot',b.model_dump(),source_snapshot)
 except Exception: fail(503,'Simulator unavailable; no data changed')
 with engine.begin() as c:
  record(c,'weather_readings','latest',snapshot['weather'])
  for k,v in snapshot['readings'].items(): record(c,'telemetry',k,v)
  for device,kind in snapshot['alarms']: alert(c,device,kind)
  audit(c,u['id'],'simulation '+b.mode); return {'mode':b.mode}
def checks(c):
 w=get(c,'weather_readings','latest'); r={d['id']:d['reading'] for d in readings(c)}
 return {'Weather freshness':'PASS' if fresh(w) else 'UNKNOWN','Required telemetry':'PASS' if all(r.get(k) for k in ['tank','battery','fog','mof','wind']) else 'UNKNOWN','Tank capacity':('PASS' if r['tank']['value']<95 else 'FAIL') if r.get('tank') else 'UNKNOWN','Equipment online':('PASS' if all(r[k]['status']=='Online' for k in ['fog','mof']) else 'FAIL') if all(r.get(k) for k in ['fog','mof']) else 'UNKNOWN','Energy availability':('PASS' if r['battery']['value']>0 else 'FAIL') if r.get('battery') else 'UNKNOWN'}
class PlanRequest(BaseModel):
 hours:Literal[1,2,4,8]=4
 mesh_area_m2:float=Field(default=2,gt=0,le=10000)
 mesh_efficiency:float=Field(default=.3,ge=0,le=1)
 fog_lwc_g_m3:float=Field(default=.2,ge=0,le=10)
 mof_mass_kg:float=Field(default=1,gt=0,le=10000)
@app.post('/api/plans')
def create_plan(b:PlanRequest,u=Depends(allowed('operator'))):
 with engine.begin() as c:
  ck=checks(c); w=get(c,'weather_readings','latest') or {}; r={d['id']:d['reading'] for d in readings(c)}
  val=lambda k: r[k]['value'] if r.get(k) else None
  inp=Inputs(humidity=w.get('humidity'),temperature_c=w.get('temperature'),fog_observed=bool(val('fog_sensor')) if val('fog_sensor') is not None else None,energy_budget_kwh=val('battery'),max_hours=b.hours,safety_ok=all(x=='PASS' for x in ck.values()),wind_m_s=val('wind'),mesh_area_m2=b.mesh_area_m2,mesh_efficiency=b.mesh_efficiency,fog_lwc_g_m3=b.fog_lwc_g_m3,mof_mass_kg=b.mof_mass_kg)
  from dataclasses import asdict
  try: computed=call('WORKER_URL','/compute',asdict(inp),plan_compute)
  except Exception: fail(503,'Planning Worker unavailable; no plan created')
  window_start=now(); window_end=(datetime.fromisoformat(window_start)+timedelta(hours=b.hours)).isoformat(); snap=add(c,'planning_inputs',{'inputs':asdict(inp),'created':window_start,'window_end':window_end,'window_hours':b.hours}); result=computed['result']; forecasts=[add(c,'forecasts',{'input_id':snap['id'],**f}) for f in computed['forecasts']]
  selected=result['recommended']; selected_forecast=None
  if selected:
   selected_forecast=next((f for f in forecasts if f['method']==selected['method'] and f['hours']==selected['hours']),None)
   if not selected_forecast: selected_forecast=add(c,'forecasts',{'input_id':snap['id'],'method':selected['method'],'hours':selected['hours'],'liters':selected['water_liters_demo'],'kwh':selected['energy_kwh_demo']})
  plan=add(c,'operating_plans',{'forecast_id':selected_forecast['id'] if selected_forecast else None,'device_id':('fog' if selected['method']=='Fog Collector' else 'mof') if selected else None,'input_id':snap['id'],'created':window_start,'window_end':window_end,'state':'Pending' if result['recommended'] else 'No Safe Option','result':result,'forecasts':forecasts,'checks':ck,'dispatch':'Not dispatched'}); [add(c,'safety_checks',{'plan_id':plan['id'],'rule_name':k,'result':v,'checked_at':now()}) for k,v in ck.items()]; audit(c,u['id'],'plan '+plan['id']); return plan
@app.get('/api/plans')
def plans(u=Depends(allowed('operator','engineer'))):
 with engine.begin() as c: return sorted([{**p,'current_checks':checks(c)} for p in rows(c,'operating_plans')],key=lambda p:p['created'],reverse=True)
@app.get('/api/plans/{key}')
def plan_detail(key:str,u=Depends(allowed('operator','engineer'))):
 with engine.begin() as c:
  p=get(c,'operating_plans',key)
  if not p: fail(404,'Plan not found')
  return {**p,'current_checks':checks(c)}
class Decision(BaseModel): decision:Literal['Approved','Rejected']
@app.post('/api/plans/{key}/decision')
def decide(key:str,b:Decision,u=Depends(allowed('operator'))):
 with engine.begin() as c:
  # Lock record for PostgreSQL; SQLite serializes writes, CAS guards duplicates.
  q=tables['operating_plans']; raw=c.execute(select(q.c.payload).where(q.c.id==key).with_for_update()).first(); p=json.loads(raw[0]) if raw else None
  if not p or p['state']!='Pending': fail(409,'Exact pending plan required')
  if b.decision=='Approved':
   ck=checks(c); snap=get(c,'planning_inputs',p['input_id']); inp=Inputs(**snap['inputs']); r={d['id']:d['reading'] for d in readings(c)}; w=get(c,'weather_readings','latest') or {}; selected=p['result']['recommended']; fog=r.get('fog_sensor'); wind=r.get('wind'); battery=r.get('battery');
   from dataclasses import replace
   current_input=replace(inp,humidity=w.get('humidity'),temperature_c=w.get('temperature'),energy_budget_kwh=battery['value'] if battery else None,wind_m_s=wind['value'] if wind else None,fog_observed=bool(fog['value']) if fog else None,safety_ok=all(v=='PASS' for v in ck.values()))
   if not all(v=='PASS' for v in ck.values()): fail(409,'Current safety FAIL or UNKNOWN — approval blocked')
   from src.model import validate
   if validate(current_input): fail(409,'Invalid current data — approval blocked')
   probability=fog_posterior(current_input.fog_observed,current_input.prior_fog,current_input.sensor_sensitivity,current_input.sensor_specificity)
   if failed_constraints(selected['method'],selected['hours'],current_input,probability): fail(409,'Current safety FAIL or UNKNOWN — approval blocked')
   for k,v in ck.items(): add(c,'safety_checks',{'plan_id':key,'rule_name':k,'result':v,'checked_at':now()})
   p['approval_checks']=ck
  p.update(state=b.decision,decided_at=now(),decided_by=u['id']); changed=c.execute(update(q).where(q.c.id==key,q.c.payload==raw[0]).values(payload=json.dumps(p,allow_nan=False),**projection('operating_plans',p)))
  if changed.rowcount!=1: fail(409,'Plan already decided')
  add(c,'operator_decisions',{'plan_id':key,'decision':b.decision,'user':u['id'],'time':p['decided_at']}); audit(c,u['id'],b.decision+' '+key)
 # Physical dispatch deliberately not implemented.
 return p
@app.get('/api/alerts')
def alerts(u=Depends(allowed('operator','technician','manager','engineer'))):
 with engine.begin() as c:
  result=[]
  for a in rows(c,'alarms'):
   if u['role']=='manager' and not a['service_impact']:continue
   if u['role']=='technician':
    ver=sorted([x for x in rows(c,'verification_records') if x.get('alarm_id')==a['id'] and x['device']==a['device'] and x['time']>=a['occurred_at']],key=lambda x:x['time'],reverse=True)
    a={**a,'can_resolve':bool(ver and ver[0]['result']=='Pass' and a['status']=='Active')}
   result.append(a)
  return result
@app.get('/api/daily')
def daily(date:str='',u=Depends(allowed('operator','engineer','manager'))):
 date=date or day()
 with engine.begin() as c:
  a=get(c,'water_production',date); b=get(c,'demand_targets',date); return {'day':date,'production':a['liters'] if a else None,'target':b['liters'] if b and b['approved'] else None,'status':('Met' if a['liters']>=b['liters'] else 'Not Met') if a and b and b['approved'] else 'Unavailable'}
@app.get('/api/report')
def report(start:str='',end:str='',u=Depends(allowed('engineer','manager'))):
 start=start or day(); end=end or day();
 try: datetime.strptime(start,'%Y-%m-%d'); datetime.strptime(end,'%Y-%m-%d')
 except ValueError: fail(422,'Invalid date format')
 if start>end: fail(422,'Invalid interval')
 with engine.begin() as c:
  prod=[x for x in rows(c,'water_production') if start<=x['day']<=end]; energy=[x for x in rows(c,'energy_readings') if start<=x['day']<=end]; target=[x for x in rows(c,'demand_targets') if start<=x['day']<=end and x['approved']]; water=sum(x['liters'] for x in prod) if prod else None; kwh=sum(x['kwh'] for x in energy) if energy else None; complete=bool(prod and target and {x['day'] for x in prod}=={x['day'] for x in target} and len({x['day'] for x in prod})==(datetime.fromisoformat(end)-datetime.fromisoformat(start)).days+1); return add(c,'reports',{'requested_by':u['id'],'created_at':now(),'start':start,'end':end,'production_l':water,'energy_kwh':kwh,'target_l':sum(x['liters'] for x in target) if target else None,'sla_pct':round(100*water/sum(x['liters'] for x in target),2) if complete and sum(x['liters'] for x in target)>0 else None,'liters_per_kwh':round(water/kwh,3) if water is not None and kwh else None,'lcow':None,'records':prod,'telemetry': [x for x in rows(c,'telemetry') if start<=local_date(x['time'])<=end] if u['role']=='engineer' else [],'weather': [x for x in rows(c,'weather_readings') if start<=local_date(x['time'])<=end] if u['role']=='engineer' else []})
@app.get('/api/quality')
def quality(u=Depends(allowed('engineer','manager'))):
 with engine.begin() as c: return rows(c,'water_quality_samples')
@app.get('/api/diagnostics')
def diagnostics(device:str='',u=Depends(allowed('technician'))):
 with engine.begin() as c: return [x for x in rows(c,'diagnostic_logs') if not device or x['device']==device]
class Verify(BaseModel): device:str; alarm_id:str|None=None; result:Literal['Pass','Fail']; kind:Literal['sensor','equipment']
@app.post('/api/verify')
def verify(b:Verify,u=Depends(allowed('technician'))):
 with engine.begin() as c:
  d=get(c,'devices',b.device)
  if not d or d['kind']!=b.kind: fail(422,'Device/type mismatch')
  alarm=next((a for a in rows(c,'alarms') if a['device']==b.device and a['status']=='Active' and (not b.alarm_id or a['id']==b.alarm_id)),None)
  if b.alarm_id and not alarm: fail(422,'Alarm/device mismatch')
  return add(c,'verification_records',{**b.model_dump(),'alarm_id':alarm['id'] if alarm else None,'technician':u['id'],'time':now()})
@app.post('/api/alerts/{key}/resolve')
def resolve(key:str,u=Depends(allowed('technician'))):
 with engine.begin() as c:
  a=get(c,'alarms',key)
  if not a or a['status']!='Active': fail(409,'Active alarm required')
  v=sorted([x for x in rows(c,'verification_records') if x['device']==a['device'] and x.get('alarm_id')==a['id'] and x['time']>=a['occurred_at']],key=lambda x:x['time'],reverse=True)
  if not v or v[0]['result']!='Pass': fail(409,'Successful verification required')
  a.update(status='Resolved',resolved_at=now()); audit(c,u['id'],'resolve '+key); return put(c,'alarms',key,a)
@app.get('/api/history')
def history(start:str='',end:str='',u=Depends(allowed('engineer','technician'))):
 with engine.begin() as c: return [x for x in rows(c,'alarms') if (not start or local_date(x['occurred_at'])>=start) and (not end or local_date(x['occurred_at'])<=end) and (get(c,'devices',x['device']) or {}).get('kind')=='equipment']
@app.get('/api/admin')
def admin(u=Depends(allowed('admin'))):
 with engine.begin() as c: return {'users':[public(x) for x in rows(c,'users')],'devices':rows(c,'devices'),'policy':get(c,'security_settings','policy')}
class Account(BaseModel): email:str=Field(min_length=5,max_length=120); name:str=Field(min_length=1,max_length=100); role:Literal['operator','engineer','technician','admin','manager']; password:str=Field(min_length=10,max_length=128)
@app.post('/api/users')
def create_user(b:Account,u=Depends(allowed('admin'))):
 with engine.begin() as c:
  if '@' not in b.email or any(x['email'].lower()==b.email.lower() for x in rows(c,'users')): fail(422,'Invalid or duplicate email')
  a=add(c,'users',{**b.model_dump(),'password':pw(b.password),'active':True}); audit(c,u['id'],'create user '+a['id']); return public(a)
class UserChange(BaseModel): active:bool|None=None; role:Literal['operator','engineer','technician','admin','manager']|None=None
@app.patch('/api/users/{key}')
def change_user(key:str,b:UserChange,u=Depends(allowed('admin'))):
 with engine.begin() as c:
  a=get(c,'users',key)
  if not a: fail(404,'User not found')
  if key==u['id'] and (b.active is False or b.role not in (None,'admin')): fail(409,'Cannot remove own administration access')
  a.update(b.model_dump(exclude_none=True)); audit(c,u['id'],'update user '+key); return public(put(c,'users',key,a))
class Device(BaseModel): id:str=Field(pattern=r'^[a-zA-Z0-9_-]{1,50}$'); name:str=Field(min_length=1,max_length=100); kind:Literal['sensor','equipment']; active:bool=True
@app.post('/api/devices')
def device(b:Device,u=Depends(allowed('admin'))):
 with engine.begin() as c: audit(c,u['id'],'registry '+b.id); return put(c,'devices',b.id,b.model_dump())
class Policy(BaseModel): session_minutes:int=Field(ge=1,le=1440)
@app.post('/api/policy')
def policy(b:Policy,u=Depends(allowed('admin'))):
 with engine.begin() as c: audit(c,u['id'],'security policy'); return put(c,'security_settings','policy',{**b.model_dump(),'updated_by':u['id'],'updated_at':now()})
@app.get('/api/audit')
def logs(start:str='',end:str='',u=Depends(allowed('admin'))):
 with engine.begin() as c: return [x for x in rows(c,'audit_logs') if (not start or local_date(x['occurred_at'])>=start) and (not end or local_date(x['occurred_at'])<=end)]
app.mount('/',StaticFiles(directory=Path(__file__).parent/'web',html=True),name='web')
