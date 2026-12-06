from fastapi import FastAPI,Header,HTTPException
from services import plan_compute
import os,hmac
app=FastAPI(title='Internal Planning Worker')
@app.post('/compute')
def compute(data:dict,x_internal_key:str=Header('')):
 if not hmac.compare_digest(x_internal_key,os.getenv('INTERNAL_KEY','local-demo-internal')):raise HTTPException(403,'Internal service only')
 return plan_compute(data)
