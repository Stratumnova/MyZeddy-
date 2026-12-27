"""No learning: isolated private-root fixture, mock authorization only for release & control transaction tests."""
from pathlib import Path
import sys,tempfile,shutil,json,urllib.request,urllib.error
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb,mobile_control as mc,mobile_worker as mw
with tempfile.TemporaryDirectory(prefix='zb-mobile-controls-') as d:
    p=Path(d)
    for f in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/f,p/f)
    def req(route,**args):return json.loads(pb.request(str(p),route,json.dumps(args)))
    def ok(route,**args):
        r=req(route,**args);assert r["ok"],(route,r);return r['data']
    mc.FINAL_LAUNCH_APPROVED=False  # Explicit fixture-only closed gate case.
    assert not req('owner-authorize',confirm=True)['ok']
    for a in ['xray-brain','xray-characters','xray-answers','xray-history','xray-sleep','xray-exam']:assert req(a)['ok'],a
    try:mw.run(p)
    except PermissionError:pass
    else:raise AssertionError('Worker failed to enforce closed gate')
    assert not (p/'workspace/runs/zeddybase').exists()
    review=ok('status')['settings_review'];assert not review['recent_changes'] and review['current']['seed']==0
    ok('draft-first',replace=True);v=ok('queue-preview');ok('queue-add',approved_sha256=v['sha256'])
    v=ok('release-preview');assert not v['authorized']
    assert not req('release-execute',approval=v['approval'])['ok']
    assert not (p/'workspace/runs/zeddybase').exists()
    # Only this disposable fixture authorizes non-training release/control tests.
    mc.FINAL_LAUNCH_APPROVED=True
    ok('owner-authorize',confirm=True)
    v=ok('release-preview');assert v['authorized'];r=ok('release-execute',approval=v['approval'])
    assert r['lessons']==100 and r['seed']==0 and not r['launched']
    assert ok('status')['released'] and not (p/'workspace/runs/zeddybase').exists()
    def control(a,args):
        v=ok('engine-preview',action=a,arguments=args);assert v['authorized']
        assert not req('engine-execute',action=a,arguments=args,approval='bad')['ok']
        return ok('engine-execute',action=a,arguments=args,approval=v['approval'])
    control('stop-at',{'step':75});assert ok('status')['stop_at']==75
    control('set',{'name':'stop_share','value':.5});assert not req('engine-preview',action='set',arguments={'name':'stop_share','value':1.1})['ok']
    control('set',{'name':'reward_step_pct','value':2});review=ok('status')['settings_review'];assert review['recent_changes'][0]['name']=='reward_step_pct' and review['recent_changes'][0]['new']==2 and review['current']['reward_step_pct']==2
    control('presleep',{'enabled':True});assert ok('status')['presleep_pause']
    control('presleep',{'enabled':False});assert not ok('status')['presleep_pause']
    mc.FINAL_LAUNCH_APPROVED=False
    assert not req('engine-execute',action='start',arguments={},approval='bad')['ok']
    assert not (p/mc.TICKET).exists()
    # Real local HTTP, no training, no app/phone connection.
    import assistant_port as ap;ap.PORT=0
    v=ok('assistant-start');url=v['url'];token=v['token']
    def rpc(method,params=None,token=token):
        data=json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params or {}}).encode()
        r=urllib.request.Request(url,data=data,headers={'Content-Type':'application/json','Authorization':'Bearer '+token})
        with urllib.request.urlopen(r,timeout=5) as f:return json.load(f)
    try:rpc('tools/list',token='wrong')
    except urllib.error.HTTPError as e:assert e.code==401
    else:raise AssertionError('Token bypass')
    tools=rpc('tools/list')['result']['tools'];assert len(tools)>=10
    v=rpc('tools/call',{'name':'status','arguments':{}});assert not v['result']['isError']
    v=rpc('tools/call',{'name':'engine_execute','arguments':{}}) if False else None
    try:rpc('tools/call',{'name':'engine_execute','arguments':{}})
    except urllib.error.HTTPError as e:assert e.code==400
    else:raise AssertionError('Unapproved mutation tool')
    rpc('tools/call',{'name':'propose_control','arguments':{'action':'start','arguments':{}}})
    assert ok('assistant-proposal')['proposal']['action']=='start'
    assert not (p/mc.TICKET).exists()
    ok('assistant-stop');assert not ok('assistant-status')['enabled']
    assert not list((p/'workspace/runs/zeddybase').glob('joint-*.json'))
print('PASS: closed launch gate, fixture release, settings journal, stop boundary, pre-Sleep toggle, token auth, suggestions only; zero trained lessons/checkpoints')
