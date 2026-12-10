import sys,os,uuid,time,json,concurrent.futures
from pathlib import Path
from dotenv import dotenv_values
import requests
D=Path('/private/tmp/pytest15439-architect-bodies')
import hashlib
if sys.argv[1:] != ['--dispatch-verified-capture']:
 raise SystemExit('dispatch requires verified shared capture')
key=dotenv_values('/Users/anr/Documents/Lab/Research/Inference/Architect/.env')['LIQUID_INFERENCE_API_KEY']
def run(pair):
 i,arm=pair;root=D/('run-'+arm);root.mkdir();rid=uuid.uuid4().hex;dest=root/'requests'/rid;dest.mkdir(parents=True)
 payload=json.loads((D/(arm+'.json')).read_text())
 assert hashlib.sha256(payload['messages'][0]['content'].encode()).hexdigest()=='9ec3633d4530d2c6816a5fa10a623ffc851a23da5e9a5a356852aa3211f3c3e2'
 assert payload['exchange']['cap_usd']==(2.24 if arm=='premium' else 0.42)
 (dest/'request.json').write_text(json.dumps(payload));from datetime import datetime,timezone
 (dest/'dispatch.utc').write_text(datetime.now(timezone.utc).isoformat());t=time.monotonic()
 res=requests.post('https://router.inference.ai.exchange/v1/chat/completions',headers={'Authorization':'Bearer '+key,'x-architect-explain':'true','x-session-id':rid},json=payload,timeout=900)
 sec=time.monotonic()-t
 try:b=res.json()
 except ValueError:b={}
 (dest/'response.json').write_text(json.dumps(dict(body=b,status=res.status_code,seconds=sec)));(root/'outcomes.json').write_text(json.dumps([dict(tag='candidate-'+str(i),task='pytest-dev__pytest-15439',policy=arm,model=b.get('model'),request=rid)]));print(arm,res.status_code,flush=True)
with concurrent.futures.ThreadPoolExecutor(4) as pool:
 futures=[]
 for i,arm in enumerate(['premium','cheapest','balanced','economy'],73):
  futures.append(pool.submit(run,(i,arm)))
  time.sleep(.25)
 for job in futures:job.result()
