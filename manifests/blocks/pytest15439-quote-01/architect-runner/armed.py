from pathlib import Path
import json,time,hashlib,sys,subprocess
from datetime import datetime
from dotenv import dotenv_values
D=Path(__file__).resolve().parent
S='pytest15439-quote-01'
M=Path.home()/'cxy-collector-data'
T=datetime.fromisoformat('2026-12-10T20:00:00+00:00').timestamp()
assert dotenv_values('/Users/anr/Documents/Lab/Research/Inference/Architect/.env').get('LIQUID_INFERENCE_API_KEY')
for arm,cap in [('premium',2.24),('cheapest',.42),('balanced',.42),('economy',.42)]:
 p=json.loads((D/(arm+'.json')).read_text())
 assert p['model']=='architect.auto:'+arm and p['exchange']=={'cap_usd':cap,'response_cache':False}
 assert hashlib.sha256(p['messages'][0]['content'].encode()).hexdigest()=='9ec3633d4530d2c6816a5fa10a623ffc851a23da5e9a5a356852aa3211f3c3e2'
assert not list(D.glob('run-*'))
print('ARMED: 20:01 UTC pending verified 20:00 shared mirror',flush=True)
while time.time()<T:time.sleep(min(10,T-time.time()))
while time.time()<T+60:
 for f in (M/'experiments'/S).glob('*/manifest.json'):
  raw=f.read_bytes();m=json.loads(raw)
  if not T-1<=datetime.fromisoformat(m['requested_utc']).timestamp()<T+30:continue
  assert m['experiment_id']==S and m['run_id']==f.parent.name and m['capture_complete']
  assert {'liquid','openrouter'}<={r['feed'] for r in m['feeds']}
  for r in m['feeds']:
   assert r['outcome']=='saved' and hashlib.sha256((M/r['file']).read_bytes()).hexdigest()==r['sha256']
  (D/'verified.json').write_text(json.dumps({'manifest':str(f),'run_id':m['run_id'],'sha256':hashlib.sha256(raw).hexdigest()}))
  print('Verified',m['run_id'],flush=True)
  time.sleep(max(0,T+60-time.time()))
  assert time.time()<T+62
  sys.exit(subprocess.call([sys.executable,str(D/'run.py'),'--dispatch-verified-capture']))
 time.sleep(.15)
sys.exit('No verified block capture by send time. No dispatch.')
