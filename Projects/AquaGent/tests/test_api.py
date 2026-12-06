import os,tempfile
os.environ['DATABASE_URL']='sqlite:///'+tempfile.mktemp(suffix='.db')
from fastapi.testclient import TestClient
from app import app, engine, rows, get, put, EventBus
import pytest,time

def client(role):
 c=TestClient(app); r=c.post('/api/login',json={'email':role+'@aquagent.demo','password':'AquaDemo!2026'}); assert r.status_code==200;return c
@pytest.mark.parametrize('role,ucs',[('operator',[1,2,3,4,5]),('engineer',[1,6,7]),('technician',[1,8]),('admin',[1,9]),('manager',[1,7,10])])
def test_login_roles(role,ucs):
 t=time.monotonic();c=client(role);assert time.monotonic()-t<3;assert c.get('/api/me').json()['use_cases']==ucs; assert c.post('/api/logout').status_code==200;assert c.get('/api/me').status_code==401

def test_invalid_login():
 c=TestClient(app);assert c.post('/api/login',json={'email':'operator@aquagent.demo','password':'bad'}).status_code==401;assert not c.cookies;assert c.get('/api/monitor').status_code==401
@pytest.mark.parametrize('role,path',[('operator','admin'),('manager','monitor'),('engineer','diagnostics'),('technician','quality'),('admin','plans'),('manager','audit')])
def test_forbidden(role,path): assert client(role).get('/api/'+path).status_code==403

def test_plans_and_decisions():
 c=client('operator');c.post('/api/simulation',json={'mode':'normal'});p=c.post('/api/plans',json={'hours':4}).json(); assert p['state']=='Pending';assert len(p['forecasts'])==2;assert len({f['input_id'] for f in p['forecasts']})==1;assert c.get('/api/plans/'+p['id']).json()['id']==p['id'];assert all(v=='PASS' for v in p['checks'].values());assert client('engineer').post('/api/plans/'+p['id']+'/decision',json={'decision':'Approved'}).status_code==403
 r=c.post('/api/plans/'+p['id']+'/decision',json={'decision':'Approved'});assert r.status_code==200;assert r.json()['decided_at'];assert r.json()['dispatch']=='Not dispatched';assert c.post('/api/plans/'+p['id']+'/decision',json={'decision':'Rejected'}).status_code==409
 p=c.post('/api/plans',json={'hours':4}).json();assert c.post('/api/plans/'+p['id']+'/decision',json={'decision':'Rejected'}).json()['state']=='Rejected'
 with engine.begin() as conn: assert not rows(conn,'command_logs');assert get(conn,'operating_plans',p['id'])['state']=='Rejected'
@pytest.mark.parametrize('mode,kind',[('threshold','Threshold exceeded'),('missing','Missing sensor'),('offline','Equipment nonresponse')])
def test_safety_alerts(mode,kind):
 c=client('operator');c.post('/api/simulation',json={'mode':'normal'});p=c.post('/api/plans',json={'hours':4}).json();c.post('/api/simulation',json={'mode':mode});c.post('/api/simulation',json={'mode':mode});assert c.post('/api/plans/'+p['id']+'/decision',json={'decision':'Approved'}).status_code==409;assert c.post('/api/plans',json={'hours':4}).json()['state']=='No Safe Option';a=[a for a in c.get('/api/alerts').json() if a['kind']==kind];assert len(a)==1;assert a[0]['occurred_at'];assert any(x['kind']==kind for x in client('manager').get('/api/alerts').json());c.post('/api/simulation',json={'mode':'normal'})

def test_monitor_reports_quality():
 c=client('operator');c.post('/api/simulation',json={'mode':'normal'});d=c.get('/api/monitor').json();assert d['weather']['humidity']==78;assert len(d['devices'])>=6;assert c.get('/api/daily').json()['status']=='Not Met';assert c.get('/api/daily?date=2000-01-01').json()['status']=='Unavailable';e=client('engineer');r=e.get('/api/report').json();assert r['energy_kwh']==2;assert r['lcow'] is None;assert e.get('/api/report?start=2026-12-05&end=2000-01-01').status_code==422;assert len(e.get('/api/quality').json())==2;assert len(client('manager').get('/api/quality').json())==2

def test_maintenance():
 o=client('operator');o.post('/api/simulation',json={'mode':'offline'});c=client('technician');a=next(a for a in c.get('/api/alerts').json() if a['device']=='fog');url='/api/alerts/'+a['id']+'/resolve';assert c.post(url).status_code==409;assert c.post('/api/verify',json={'device':'fog','result':'Pass','kind':'sensor'}).status_code==422;assert c.post('/api/verify',json={'device':'fog','result':'Fail','kind':'equipment'}).status_code==200;assert c.post(url).status_code==409;assert c.post('/api/verify',json={'device':'fog','result':'Pass','kind':'equipment'}).status_code==200;assert c.post(url).json()['status']=='Resolved';assert c.get('/api/diagnostics?device=fog').json();assert c.get('/api/history').json();assert c.post('/api/verify',json={'device':'tank','result':'Pass','kind':'sensor'}).status_code==200;o.post('/api/simulation',json={'mode':'normal'})

def test_admin():
 c=client('admin');r=c.post('/api/users',json={'name':'QA','email':'qa@aquagent.demo','password':'QAtest!12345','role':'manager'});assert r.status_code==200;u=r.json();assert 'password' not in u;d=TestClient(app);assert d.post('/api/login',json={'email':u['email'],'password':'QAtest!12345'}).status_code==200;assert d.get('/api/monitor').status_code==403;assert c.patch('/api/users/'+u['id'],json={'role':'engineer'}).status_code==200;assert d.get('/api/monitor').status_code==200;assert c.patch('/api/users/'+u['id'],json={'active':False}).status_code==200;assert d.get('/api/me').status_code==401;assert d.post('/api/login',json={'email':u['email'],'password':'QAtest!12345'}).status_code==401;assert c.post('/api/devices',json={'id':'qa','name':'QA','kind':'sensor'}).status_code==200;assert c.post('/api/devices',json={'id':'qa','name':'QA updated','kind':'sensor'}).json()['name']=='QA updated';assert c.post('/api/policy',json={'session_minutes':1}).status_code==200;assert c.get('/api/audit').json();assert c.get('/api/audit?start=2000-01-01&end=2000-01-02').json()==[];assert c.post('/api/policy',json={'session_minutes':60}).status_code==200

def test_policy_next_request():
 a=client('admin');c=client('manager');import hashlib
 key=hashlib.sha256(c.cookies['aq_session'].encode()).hexdigest()
 with engine.begin() as conn:
  s=get(conn,'sessions',key);s['created']-=120;put(conn,'sessions',key,s)
 assert c.get('/api/me').status_code==200;a.post('/api/policy',json={'session_minutes':1});assert c.get('/api/me').status_code==401;a.post('/api/policy',json={'session_minutes':60})

def test_observer_isolation():
 b=EventBus();seen=[]
 def broken(e):raise RuntimeError('failure')
 b.subscribe(broken);b.subscribe(seen.append);b.publish('event');assert seen==['event']

def test_source_inputs_and_validation():
 c=client('operator'); assert c.post('/api/simulation',json={'mode':'normal','humidity':101}).status_code==422
 assert c.post('/api/simulation',json={'mode':'normal','humidity':70,'temperature':29,'energy':5,'fog':0,'wind':2}).status_code==200
 p=c.post('/api/plans',json={'hours':4,'mesh_area_m2':4,'mof_mass_kg':2}).json();assert p['result']['fog_probability']<.1;assert p['result']['recommended']['method']=='MOF Collector';assert c.post('/api/plans',json={'hours':3}).status_code==422
 c.post('/api/simulation',json={'mode':'normal','fog':None});p=c.post('/api/plans',json={'hours':4}).json();assert p['result']['fog_probability']==.35;assert p['result']['warnings'];c.post('/api/simulation',json={'mode':'normal'})

def test_missing_history_and_relational_integrity():
 from sqlalchemy import inspect
 from app import tables
 assert len(tables)==23 # 22 approved tables plus sessions
 assert len(inspect(engine).get_foreign_keys('operating_plans'))==3
 c=client('operator');c.post('/api/simulation',json={'mode':'normal'});c.post('/api/simulation',json={'mode':'missing'});d=c.get('/api/monitor').json();assert next(x for x in d['devices'] if x['id']=='battery')['reading'] is None
 e=client('engineer');r=e.get('/api/report').json();assert any(x.get('archived') for x in r['telemetry']);assert e.get('/api/report?start=2000-01-01&end=2000-01-03').json()['sla_pct'] is None;c.post('/api/simulation',json={'mode':'normal'})

def test_internal_services():
 from worker import app as w
 from gateway import app as g
 from services import plan_compute
 from dataclasses import asdict
 from src.model import Inputs
 data=asdict(Inputs(humidity=78,temperature_c=28,fog_observed=True,energy_budget_kwh=5));wc=TestClient(w);gc=TestClient(g);header={'X-Internal-Key':'local-demo-internal'}
 assert wc.post('/compute',json=data).status_code==403;assert gc.post('/snapshot',json={'mode':'normal'}).status_code==403
 assert wc.post('/compute',json=data,headers=header).json()==plan_compute(data);assert gc.post('/snapshot',json={'mode':'offline'},headers=header).json()['alarms']==[['fog','Equipment nonresponse']]
