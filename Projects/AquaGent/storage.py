"""Portable relational projection of the Lab 5 ER model. JSON payload retains UI snapshots.
The same application runs on SQLite for demonstrations and PostgreSQL for target deployment.
"""
from sqlalchemy import MetaData,Table,Column,String,Text,ForeignKey,Index,create_engine,event,Float,Integer,Boolean
import os,json
engine=create_engine(os.getenv('DATABASE_URL','sqlite:///./aquagent.db'))
if engine.dialect.name=='sqlite':
 @event.listens_for(engine,'connect')
 def fk(dbapi,record): dbapi.execute('PRAGMA foreign_keys=ON')
meta=MetaData()
# physical primary keys follow the approved ER diagram; SQLAlchemy key id is a repository alias.
keys={'roles':'role_id','users':'user_id','security_settings':'setting_key','sessions':'session_id','devices':'device_id','telemetry':'reading_id','weather_readings':'weather_id','planning_inputs':'input_id','forecasts':'forecast_id','operating_plans':'plan_id','safety_checks':'check_id','operator_decisions':'decision_id','command_logs':'command_id','alarms':'alarm_id','water_production':'production_id','demand_targets':'target_id','energy_readings':'energy_id','water_quality_samples':'sample_id','diagnostic_logs':'entry_id','verification_records':'verification_id','reports':'report_id','audit_logs':'event_id','cost_inputs':'cost_id'}
# Each tuple: physical field, target table, nullable, unique.
fks={'users':[('role_id','roles',False,False)],'security_settings':[('updated_by','users',True,False)],'sessions':[('user_id','users',False,False)],'audit_logs':[('actor_user_id','users',True,False)],'forecasts':[('input_id','planning_inputs',False,False)],'operating_plans':[('input_id','planning_inputs',False,False),('forecast_id','forecasts',True,False),('device_id','devices',True,False)],'safety_checks':[('plan_id','operating_plans',False,False)],'operator_decisions':[('plan_id','operating_plans',False,True),('operator_user_id','users',False,False)],'command_logs':[('plan_id','operating_plans',False,False),('device_id','devices',False,False)],'telemetry':[('device_id','devices',False,False)],'alarms':[('device_id','devices',True,False)],'diagnostic_logs':[('device_id','devices',False,False)],'verification_records':[('alarm_id','alarms',True,False),('device_id','devices',False,False),('technician_user_id','users',False,False)],'reports':[('requested_by','users',False,False)],'water_production':[('device_id','devices',False,False)],'energy_readings':[('device_id','devices',False,False)],'water_quality_samples':[('device_id','devices',True,False)]}
# Searchable columns and field dictionary aliases. Nullable where demo lacks measurements.
fields={'roles':['role_name'],'users':['username','password_hash','active'],'devices':['device_code','device_type','method','active','status'],'security_settings':['setting_value','updated_at'],'audit_logs':['action','outcome','occurred_at'],'planning_inputs':['window_start','window_end','input_snapshot','model_version'],'forecasts':['method','duration_h','water_l','energy_kwh','availability'],'operating_plans':['status','settings'],'safety_checks':['rule_name','result','checked_at'],'operator_decisions':['action','decided_at'],'command_logs':['state','sent_at','ack_at','idempotency_key'],'weather_readings':['temperature_c','humidity_pct','wind_mps','observed_at','validity'],'telemetry':['parameter','value','unit','measured_at','validity'],'alarms':['source','event_type','severity','state','occurred_at','service_impact','source_event_key'],'diagnostic_logs':['message','occurred_at'],'verification_records':['check_type','result','verified_at'],'demand_targets':['local_day','target_l','approved','approved_at'],'reports':['period_start','period_end','indicators','created_at'],'cost_inputs':['period_start','period_end','amount','currency','basis'],'water_production':['local_day','liters','recorded_at','validity'],'energy_readings':['period_start','period_end','kwh','validity'],'water_quality_samples':['parameter','value','unit','sampled_at','status']}
unique={'role_name','username','device_code','idempotency_key','source_event_key'}
numeric={'temperature_c','humidity_pct','wind_mps','water_l','energy_kwh','value','target_l','liters','kwh','amount'}
boolean={'active','approved','service_impact'}
tables={}
for t,k in keys.items():
 cols=[Column(k,String(100),key='id',primary_key=True),Column('payload',Text,nullable=False)]
 for field,target,nullable,uniq in fks.get(t,[]): cols.append(Column(field,String(100),ForeignKey(target+'.id'),nullable=nullable,unique=uniq))
 for field in fields.get(t,[]): cols.append(Column(field,Float if field in numeric else Boolean if field in boolean else Integer if field=='duration_h' else Text,unique=field in unique or (t=='demand_targets' and field=='local_day')))
 tables[t]=Table(t,meta,*cols)
for name,t,cols in [('ix_telemetry_device_time','telemetry',['device_id','measured_at']),('ix_alarms_device_time','alarms',['device_id','occurred_at']),('ix_weather_time','weather_readings',['observed_at']),('ix_production_day','water_production',['local_day']),('ix_energy_interval','energy_readings',['period_start','period_end']),('ix_audit_time','audit_logs',['occurred_at']),('ix_quality_time','water_quality_samples',['sampled_at']),('ix_diagnostic_device_time','diagnostic_logs',['device_id','occurred_at']),('ix_alarm_impact_time','alarms',['service_impact','occurred_at'])]: Index(name,*(tables[t].c[x] for x in cols))
meta.create_all(engine)
# Map existing domain fields to canonical relational columns.
def projection(t,v):
 a=dict(v); k=v['id']; aliases={'roles':{'role_name':'name'},'users':{'role_id':'role','username':'email','password_hash':'password'},'devices':{'device_type':'kind'},'sessions':{'user_id':'user'},'audit_logs':{'actor_user_id':'actor'},'planning_inputs':{'input_snapshot':'inputs','window_start':'created'},'forecasts':{'duration_h':'hours','water_l':'liters','energy_kwh':'kwh'},'operating_plans':{'status':'state','settings':'result'},'operator_decisions':{'operator_user_id':'user','action':'decision','decided_at':'time'},'telemetry':{'device_id':'device','measured_at':'time'},'weather_readings':{'temperature_c':'temperature','humidity_pct':'humidity','observed_at':'time'},'alarms':{'device_id':'device','event_type':'kind','state':'status'},'diagnostic_logs':{'device_id':'device'},'verification_records':{'device_id':'device','technician_user_id':'technician','check_type':'kind','verified_at':'time'},'demand_targets':{'local_day':'day','target_l':'liters'},'reports':{'period_start':'start','period_end':'end'},'water_production':{'local_day':'day'},'energy_readings':{'period_start':'day','period_end':'day'},'water_quality_samples':{'sampled_at':'time'}}
 for target,src in aliases.get(t,{}).items(): a[target]=v.get(src)
 if t=='devices':a['device_code']=k
 if t=='alarms':a['source_event_key']=k;a['source']=v.get('device')
 if t=='safety_checks':a['plan_id']=v.get('plan_id',k)
 if t in ('water_production','energy_readings'):a['device_id']=v.get('device_id','fog')
 if t=='security_settings':a['setting_value']=str(v.get('session_minutes'))
 if t=='reports':a['indicators']=v
 if t=='planning_inputs':a['model_version']='academic-demo-1'
 if t in ('telemetry','weather_readings','water_production','energy_readings'):a['validity']='Simulated' if v.get('valid',True) else 'Unavailable'
 if t=='forecasts':a['availability']='Estimated'
 result={}
 for col in tables[t].c:
  if col.key in ('id','payload'):continue
  value=a.get(col.key)
  if isinstance(value,(dict,list)):value=json.dumps(value)
  result[col.key]=value
 return result
