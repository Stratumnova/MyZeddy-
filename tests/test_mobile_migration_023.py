from pathlib import Path
import tempfile,shutil,json,sys,hashlib
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb,mobile_backup as mb
with tempfile.TemporaryDirectory(prefix='zb-023-migration-') as d:
 p=Path(d);old=Path(sys.argv[1]);shutil.copyfile(old,p/'runtime.zip');(p/'runtime.sha256').write_text(mb.sha(old)+'\n')
 def ok(action,**a):
  r=json.loads(pb.request(str(p),action,json.dumps(a)));assert r['ok'],(action,r);return r['data']
 ok('status');ok('birth-prepare');before=ok('draft');assert len(before['queue'])==1
 # Old payload and all prior state archived; new bridge only changed three exact files.
 for n in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/n,p/('runtime-next'+Path(n).suffix))
 result=mb.migrate(p);assert result['restored']
 after=ok('draft')
 assert before['queue']==after['queue'] and after['queue_held'] and not ok('status')['hatched']
 assert (p/'state-archives'/result['archive']/'old-workspace').is_dir()
 assert not (p/'workspace/runs/zeddybase').exists() and not (p/'android-launch.json').exists()
 assert ok('hatch',confirm=True)['hatched']
print('PASS: exact 0.2.2 → 0.2.3 payload migration preserves queue and zero state; old workspace archived; no training')
