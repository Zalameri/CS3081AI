from fastapi import FastAPI,Header,HTTPException
from services import source_snapshot
import os,hmac
app=FastAPI(title='Internal Device Gateway (Simulator only)')
@app.post('/snapshot')
def snapshot(data:dict,x_internal_key:str=Header('')):
 if not hmac.compare_digest(x_internal_key,os.getenv('INTERNAL_KEY','local-demo-internal')):raise HTTPException(403,'Internal service only')
 return source_snapshot(data)
