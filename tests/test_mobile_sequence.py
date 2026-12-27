"""No training. Fixture-only queue/arm controls and pure boundary decisions."""
from pathlib import Path
import sys,tempfile,shutil,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb,mobile_control as mc,mobile_sequence as seq
with tempfile.TemporaryDirectory(prefix='zb-sequence-') as d:
    p=Path(d)
    for f in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/f,p/f)
    def req(route,**a):return json.loads(pb.request(str(p),route,json.dumps(a)))
    def ok(route,**a):
        r=req(route,**a);assert r['ok'],(route,r);return r['data']
    mc.FINAL_LAUNCH_APPROVED=True
    ok('owner-authorize',confirm=True);ok('draft-first',replace=True)
    x=ok('queue-preview');ok('queue-add',approved_sha256=x['sha256'])
    x=ok('release-preview');ok('release-execute',approval=x['approval'])
    x=ok('generate-check',count=100,bytes='all',style='period')
    ok('draft-generate',count=100,bytes='all',style='period',approved_sha256=x['sha256'])
    x=ok('queue-preview');ok('queue-add',approved_sha256=x['sha256'])
    q=ok('queue-info')['sets'][0];exam=ok('engine-exams')['exams'][0]['id']
    ok('queue-assign-exam',id=q['id'],exam=exam);ok('queue-mode',mode='sequence',confirm=True)
    x=ok('sequence-preview');assert not x['authorized'] and len(x['plan']['remaining'])==1
    assert not req('sequence-arm',approval=x['approval'])['ok']
    seq.SEQUENCE_READY=True
    x=ok('sequence-preview');assert x['authorized']
    assert not req('sequence-arm',approval='wrong')['ok']
    v=ok('sequence-arm',approval=x['approval']);assert v['armed']
    cfg=mc.load(p/'workspace/z111/engine/r12-run.json')
    s=dict(last_save=100,running=False,unconfirmed=0,waiting_before_sleep=None,stop_request=None,growth_pause=None)
    q=v['remaining'];e=dict(step=100,passed=True)
    def check(**kw):
        a=dict(v=v,cfg=cfg,s=s,entries=q,exam=e,normal_end=True,config_sha=v['config_sha'],settings_sha=v['settings_sha']);a.update(kw);return seq.decision(**a)
    assert check()=='advance'
    for case in [dict(normal_end=False),dict(entries=[]),dict(entries=[dict(q[0],sha256='changed')]),dict(config_sha='changed'),dict(settings_sha='changed'),
        dict(s=dict(s,running=True)),dict(s=dict(s,waiting_before_sleep=100)),dict(s=dict(s,stop_request={} or True)),dict(s=dict(s,growth_pause=True)),dict(s=dict(s,last_save=75)),dict(exam=None),dict(exam=dict(step=100,passed=False))]:
        assert check(**case)!='advance',case
    assert not ok('sequence-hold')['armed'];assert check(v=ok('sequence-status'))=='not armed'
    mc.FINAL_LAUNCH_APPROVED=False;seq.SEQUENCE_READY=False
    assert not (p/mc.TICKET).exists() and not (p/'workspace/runs/zeddybase').exists()
print('PASS: exact queued set binding, owner approval, hold, 12 fail-closed transition cases; no lesson, save, or trainer start')
