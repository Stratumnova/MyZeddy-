"""Disposable manually assembled saves. No lessons, optimizer updates, Sleep, trainer or actual launch."""
import json,sys,tempfile,shutil,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb,mobile_control as mc,mobile_exam as me,mobile_sequence as seq
def solves_no_private(v):
    def check(x):
        if isinstance(x,dict):return all(k not in ('wrong','private','prompt','answer') and check(a) for k,a in x.items())
        if isinstance(x,list):return all(check(a) for a in x)
        return True
    return check(v)
with tempfile.TemporaryDirectory(prefix='zb-transaction-fixture-') as d:
    base=Path(d)
    for f in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/f,base/f)
    def req(route,**a):return json.loads(pb.request(str(base),route,json.dumps(a)))
    def ok(route,**a):
        r=req(route,**a);assert r['ok'],(route,r);return r['data']
    assert ok('rollback-list')['saves']==[]
    mc.FINAL_LAUNCH_APPROVED=True
    ok('owner-authorize',confirm=True);ok('draft-first',replace=True)
    q=ok('queue-preview');ok('queue-add',approved_sha256=q['sha256'])
    p=ok('release-preview');ok('release-execute',approval=p['approval'])
    import trainer_candidate as tc,rollback as rb
    t=tc.Trainer();rows=t.bind_curriculum();workspace=base/'workspace';run=workspace/'runs/zeddybase';run.mkdir()
    parent=t.save(run)
    for step in (25,50,75,100):
        t.meta.update(step=step,absolute_lesson_step=step,mailbox_report=dict(step=step))
        t.opt.step=step
        t.items={i+1:(r[1].encode(),r[2].encode(),None) for i,r in enumerate(rows[:step])}
        parent=t.save(run,parent)
    def saves():return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in run.glob('*') if p.name.startswith(('joint-','neural-','governance-'))}
    original=saves()
    assert not req('engine-boundary')['ok']
    assert not ok('xray-exam',step=100)['available']
    # A committed checkpoint without an exam is not complete. No final-boundary scan.
    status=ok('status');assert status['run_phase']=='exam_recovery_required' and not status['run_complete']
    assert not req('scan-create')['ok']
    import fcntl
    with (base/'android-worker.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        status=ok('status');assert status['running'] and status['worker_active'] and not status['trainer_confirmed'] and status['run_phase']=='finalizing_exam' and not status['run_complete']
        assert not req('scan-create')['ok']
        fcntl.flock(lock,fcntl.LOCK_UN)
    p=ok('exam-recovery-preview');assert p['authorized']
    assert not req('exam-recover',approval='stale',confirm=True)['ok']
    assert not req('exam-recover',approval=p['approval'])['ok']
    # Inference-only administration with the real sealed exam; no raw item in UI.
    assert ok('exam-recover',approval=p['approval'],confirm=True)['ok']
    v=ok('engine-boundary');assert v['exam_ready'] and v['state']=='committed'
    assert not v['passed'] and ok('xray-exam',step=100)['available']
    status=ok('status');assert status['run_complete'] and status['run_phase']=='complete'
    import zipfile
    ok('scan-create')
    with zipfile.ZipFile(base/'observatory-export.zip') as z:
        scan=json.loads(z.read('scan.json'));assert scan['details_version']==3 and scan['captured_utc'] and scan['run_completion']['run_complete']
        assert scan['snapshots'][-1]['xray']['exam']['available']
    assert solves_no_private(v)
    out=run.with_name(run.name+'-exam');marker=out/'admin-00100.json'
    m=json.loads(marker.read_bytes());m['state']='prepared';marker.write_text(json.dumps(m))
    assert not req('engine-boundary')['ok'] and not ok('xray-exam',step=100)['available']
    p=ok('exam-recovery-preview');assert p['authorized'];ok('exam-recover',approval=p['approval'],confirm=True)
    assert ok('engine-boundary')['exam_ready'] and original==saves()
    # Real rollback interruption and recovery: no checkpoint byte differences.
    p=ok('rollback-preview',step=75);assert p['apply_enabled']
    assert not req('rollback-apply',step=75,approval='bad',confirm=True)['ok']
    assert not req('rollback-apply',step=75,approval=p['digest'])['ok']
    try:rb.apply(75,p['digest'],_fault='moving')
    except RuntimeError:pass
    else:raise AssertionError('Expected injected interruption')
    p=ok('rollback-recovery-preview');assert p['authorized']
    assert not req('rollback-recover',approval='bad',confirm=True)['ok']
    ok('rollback-recover',approval=p['approval'],confirm=True)
    assert original==saves() and ok('engine-boundary')['exam_ready']
    # Explicit apply archives the exam and later save; earlier hashes unchanged.
    p=ok('rollback-preview',step=75);r=ok('rollback-apply',step=75,approval=p['digest'],confirm=True)
    assert r['rolled_back_to']==75 and not marker.exists()
    assert all(original[k]==v for k,v in saves().items()) and len(saves())<len(original)
    assert ok('status')['saved']==75 and not ok('sequence-status')['armed']
    assert not (base/mc.TICKET).exists()
    mc.FINAL_LAUNCH_APPROVED=False
    assert not req('rollback-apply',step=50,approval='bad',confirm=True)['ok']
print('PASS: v3 exam verification, incomplete marker refusal, recovery, owner approval, interruption/undo, rollback archive and no launch')
