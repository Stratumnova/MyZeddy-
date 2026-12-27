"""Checkpoint publication without learning, using the actual packaged runtime."""
from pathlib import Path
import sys,tempfile,shutil
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb,mobile_worker as mw
with tempfile.TemporaryDirectory(prefix='zb-publication-fixture-') as d:
    base=Path(d)
    for n in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/n,base/n)
    pb.init(base)
    result=mw.publication_selfcheck(base)
    assert result==dict(governance=True,joint=True,approval=True,presleep=True,no_overwrite=True,training_started=False)
    assert not (base/'workspace/runs/zeddybase').exists()
    print('PASS: all four atomic publication paths, conflict refusal, exact marker recovery, zero model learning')
