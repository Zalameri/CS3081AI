"""Internal planning and simulator contracts. Optional process isolation via HTTP."""
import os,json
from urllib.request import Request,urlopen
from dataclasses import asdict
from datetime import datetime,timezone
from src.model import Inputs,METHODS,ENERGY_RATE_KWH
from src.decision import evaluate
from src.strategies import forecast

def plan_compute(data):
 x=Inputs(**data); result=evaluate(x); outputs=[]
 if result['fog_probability'] is not None:
  for method in METHODS:
   outputs.append({'method':method,'hours':x.max_hours,'liters':forecast(method,x,x.max_hours,result['fog_probability']),'kwh':x.max_hours*ENERGY_RATE_KWH[method]})
 return {'result':result,'forecasts':outputs}
def source_snapshot(data):
 time=datetime.now(timezone.utc).isoformat(); mode=data['mode']; readings={}
 for k,val,unit in [('tank',data.get('tank',42),'%'),('battery',data.get('energy',5),'kWh'),('fog_sensor',data.get('fog',1),'boolean'),('fog',1,'status'),('mof',1,'status'),('wind',data.get('wind',2),'m/s')]:
  valid=val is not None; state='Online'
  if mode=='threshold' and k=='tank':val=99
  if mode=='missing' and k=='battery':val=None;valid=False
  if mode=='offline' and k=='fog':val=0;state='Offline'
  readings[k]={'device':k,'value':val,'unit':unit,'time':time,'status':state,'valid':valid}
 alarms=[]
 if readings['tank']['value']>=95:alarms.append(['tank','Threshold exceeded'])
 if not readings['battery']['valid']:alarms.append(['battery','Missing sensor'])
 if readings['fog']['status']=='Offline':alarms.append(['fog','Equipment nonresponse'])
 return {'weather':{'temperature':data.get('temperature',28),'humidity':data.get('humidity',78),'time':time,'source':'Weather Data Source (simulated)'},'readings':readings,'alarms':alarms}
def call(name,path,data,local):
 endpoint=os.getenv(name)
 if not endpoint:return local(data)
 req=Request(endpoint.rstrip('/')+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json','X-Internal-Key':os.environ.get('INTERNAL_KEY','local-demo-internal')},method='POST')
 with urlopen(req,timeout=4) as response:return json.load(response)
