from pathlib import Path
import tempfile,shutil,sys,json
# Each run loads an engine module tree bound to one private workspace.
if len(sys.argv)==1:
 import subprocess
 for topic in range(9):
  subprocess.run([sys.executable,'-B',__file__,str(topic)],check=True)
 sys.exit(0)
sys.path.insert(0,str(Path('pet/src/main/python').resolve()))
import portable_bridge as pb,guided
for i,name in [(int(sys.argv[1]),guided.TOPICS[int(sys.argv[1])])]:
 with tempfile.TemporaryDirectory() as t:
  b=Path(t)
  for fn in ('runtime.zip','runtime.sha256'):shutil.copy('pet/src/main/assets/'+fn,b/fn)
  def api(a,**kwargs):
   r=json.loads(pb.request(t,a,json.dumps(kwargs)))
   assert r['ok'],(a,r.get('error'))
   return r['data']
  api('hatch',confirm=True)
  first=api('guided-preview',topic=i,seed=25)
  assert first==api('guided-preview',topic=i,seed=25)
  assert not json.loads(pb.request(t,'guided-queue',json.dumps(dict(topic=i,seed=25,approval='stale',confirm=True))))['ok']
  api('guided-queue',topic=i,seed=25,approval=first['approval'],confirm=True)
  q=api('draft')['queue'][0];assert len(q['rows'])==100
  e=json.loads((b/'workspace'/q['exam_file']).read_text())['items']
  assert len(e)==100 and len({x['prompt'] for x in e}|{r[1] for r in q['rows']})==200
  assert not json.loads(pb.request(t,'guided-preview','{"topic":0}'))['ok']
  assert api('queue-check')['count']==100 and api('status')['unborn']
  assert api('release-preview')['lessons']==100
  print(name,'PASS')
  break
