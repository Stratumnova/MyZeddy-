"""No learning, no actual launch. Synthetic exact checkpoint + v3 published result through real queue handoff."""
from pathlib import Path
import sys,tempfile,shutil,json
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb,mobile_control as mc,mobile_sequence as seq,mobile_exam as me
with tempfile.TemporaryDirectory(prefix='zb-sequence-integration-') as d:
    p=Path(d);w=p/'workspace'
    for f in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/f,p/f)
    def req(route,**a):return json.loads(pb.request(str(p),route,json.dumps(a)))
    def ok(route,**a):
        r=req(route,**a);assert r['ok'],(route,r);return r['data']
    mc.FINAL_LAUNCH_APPROVED=True;seq.SEQUENCE_READY=True
    ok('owner-authorize',confirm=True);ok('draft-first',replace=True)
    a=ok('queue-preview');ok('queue-add',approved_sha256=a['sha256'])
    a=ok('release-preview');ok('release-execute',approval=a['approval'])
    a=ok('generate-check',count=100,bytes='all',style='period')
    ok('draft-generate',count=100,bytes='all',style='period',approved_sha256=a['sha256'])
    a=ok('queue-preview');ok('queue-add',approved_sha256=a['sha256'])
    q=ok('queue-info')['sets'][0];exam=ok('engine-exams')['exams'][0]['id']
    ok('queue-assign-exam',id=q['id'],exam=exam);ok('queue-mode',mode='sequence',confirm=True)
    a=ok('sequence-preview');ok('sequence-arm',approval=a['approval'])
    import trainer_candidate as tc
    t=tc.Trainer();rows=t.bind_curriculum();rd=w/'runs/zeddybase';rd.mkdir();parent=t.save(rd)
    for step in (25,50,75,100):
        t.meta.update(step=step,absolute_lesson_step=step,mailbox_report=dict(step=step));t.opt.step=step
        t.items={i+1:(r[1].encode(),r[2].encode(),None) for i,r in enumerate(rows[:step])}
        parent=t.save(rd,parent)
    # Deliberately fabricated all-correct result, using the real publication API only inside a disposable fixture.
    # Does not imply any model has learned. No actual training or worker starts.
    def synthetic(it):
        a=it['answer'].encode();return True,[True]*(len(a)+1),a
    ea=me.admin(w);assert ea.administer(w,100,examine=synthetic)['ok']
    assert ok('engine-boundary')['passed']
    assert seq.advance(p,True),seq.status(p)
    v=ok('status');assert v['lessons']==200 and v['saved']==100
    tick=mc.load(p/mc.TICKET);assert tick['sequence_id']==seq.status(p)['sequence_id']
    assert not mc.busy(p) and not (rd/'joint-00200.json').exists()
    ok('sequence-hold');mc.cancel_pending(p)
    assert not (p/mc.TICKET).exists()
    mc.FINAL_LAUNCH_APPROVED=False;seq.SEQUENCE_READY=False
print('PASS: v3 committed synthetic pass publishes exact next set and owner-bound ticket; no worker, no training')
