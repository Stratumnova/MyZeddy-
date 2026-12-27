"""Host fixture; no training/launch and no PIT engine import."""
from pathlib import Path
import sys,tempfile,shutil,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb
with tempfile.TemporaryDirectory(prefix='zb-portable-test-') as d:
    p=Path(d)
    for f in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/f,p/f)
    def request(action,**args):
        return json.loads(pb.request(str(p),action,json.dumps(args)))
    a=request('status');assert a['ok'] and a['data']['unborn'] and not a['data']['training_enabled'],a
    a=request('runtime-selfcheck');assert a['ok'] and a['data']['weights']==0 and a['data']['step']==0 and a['data']['seed']==0,a
    assert not (p/'workspace/runs/zeddybase').exists()
    assert Path(sys.modules['trainer_candidate'].__file__).resolve().is_relative_to((p/'workspace').resolve())
    a=request('draft-first',replace=True);assert a['ok'] and len(a['data']['rows'])==100,a
    assert request('draft-check')['data']['complete_set']
    a=request('queue-preview');assert a['ok'],a
    assert request('queue-add',approved_sha256=a['data']['sha256'])['ok']
    assert request('queue-info')['data']['count']==1
    for forbidden in ['engine-execute','release-execute','rollback-apply','start','train','shell','engine-preview']:
        assert not request(forbidden)['ok']
    assert not (p/'workspace/runs/zeddybase').exists()
    assert request('run-report',phase='pre')['ok']
    file=p/'workspace/z111/engine/reward_v2.py';file.write_bytes(file.read_bytes()+b'\n')
    assert not request('status')['ok']
print('PASS: isolated embedded payload, seed 0 empty fixture, original curriculum, queue, report, tamper refusal, training locked')
