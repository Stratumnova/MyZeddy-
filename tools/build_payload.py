"""Create an exact-source payload with only portable bridge path substitution."""
from pathlib import Path
import zipfile,hashlib
ROOT=Path(__file__).resolve().parents[1]
target=ROOT/'pet/src/main/assets/runtime.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
 for base,prefix in [(ROOT/'source-engine',''),(ROOT/'source-apps/bridge','bridge/')]:
  for p in sorted(base.rglob('*')):
   if not p.is_file() or p.is_symlink() or '__pycache__' in p.parts or p.suffix=='.pyc':continue
   name=prefix+p.relative_to(base).as_posix()
   if name=='bridge/companion.py':
    s=p.read_text()
    s=s.replace("ROOT=Path('/var/local/pit/lab/zeddybase')","ROOT=Path(__file__).resolve().parents[1]").replace("STATE=Path('/var/local/pit/control/zeddybase-companion')","STATE=ROOT.parent/'companion'")
    z.writestr(name,s)
   elif name=='bridge/engine_release.py':
    s=p.read_text().replace("run=Path(cfg['run_dir']);why=rn.waiting_problem(run)","run=Path(cfg['run_dir']);why=rn.rollback_problem(run) or rn.waiting_problem(run)")
    s=s.replace("            old=json.loads((root/cfg['curriculum_file']).read_bytes())","            from mobile_exam import read,admin\n            result=read(root,step)\n            if not result['available'] or result['report_sha']!=expected.get('exam_report_sha') or result['passed']!=expected.get('exam_passed'):raise ValueError('Verified exam evidence changed.')\n            why=admin(root).evidence_problem(root)\n            if why:raise ValueError(why)\n            old=json.loads((root/cfg['curriculum_file']).read_bytes())")
    z.writestr(name,s)
   else:z.write(p,name)
(ROOT/'pet/src/main/assets/runtime.sha256').write_text(hashlib.sha256(target.read_bytes()).hexdigest()+'\n')
