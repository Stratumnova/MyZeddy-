'''Test actual manual gate and full read-only trainer preflight; never train.'''
from pathlib import Path
import sys,tempfile,shutil,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb,mobile_control as mc,mobile_sequence as seq
assert mc.FINAL_LAUNCH_APPROVED is True and seq.SEQUENCE_READY is False
with tempfile.TemporaryDirectory(prefix='zb-manual-birth-') as d:
    p=Path(d)
    for f in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/f,p/f)
    def req(route,**args):return json.loads(pb.request(str(p),route,json.dumps(args)))
    def ok(route,**args):
        r=req(route,**args);assert r['ok'],(route,r);return r['data']
    s=ok('status');assert s['unborn'] and not s['released'] and s['manual_controls_available'] and not s['training_enabled']
    v=ok('birth-prepare');assert v['lessons']==100 and not v['released'] and v==ok('birth-prepare')
    rows=ok('first-preview')['rows'];assert ok('draft')['queue'][0]['rows']==rows
    assert ok('queue-info')['sets'][0]['sha256']==v['sha256']
    assert 'first_set_ready' in ok('run-report',phase='pre')['markdown']
    v=ok('release-preview');assert not v['authorized'] and v['rows']==rows
    assert not req('release-execute',approval=v['approval'])['ok']
    assert not req('owner-authorize',confirm=False)['ok']
    ok('owner-authorize',confirm=True)
    v=ok('release-preview');assert v['authorized']
    assert not req('release-execute',approval='stale')['ok']
    r=ok('release-execute',approval=v['approval']);assert r['lessons']==100 and r['seed']==0 and not r['launched']
    s=ok('status');assert s['released'] and s['stop_at']==100 and s['saved'] is None and s['stop_share']==.5 and s['space_share']==.055
    run=p/'workspace/runs/zeddybase'
    pb.reset_modules(p/'workspace');pb.init(p)
    import trainer_candidate as tc
    tc.verify_loaded_settings();tc.verify_release_integrity();tc.preflight(run)
    v=ok('engine-preview',action='start',arguments={});assert v['authorized']
    assert not req('engine-execute',action='start',arguments={},approval='bad')['ok']
    ok('engine-execute',action='start',arguments={},approval=v['approval'])
    assert (p/mc.TICKET).is_file()
    ok('cancel-launch',confirm=True)
    assert not (p/mc.TICKET).exists() and not run.exists()
    assert not ok('sequence-status')['armed']
print('PASS: actual manual gate, exact approved rows, report, unauthorized refusal, fixture release, fresh trainer preflight, ticket and cancellation; zero training')
