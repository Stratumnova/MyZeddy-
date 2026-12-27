"""Real PIT-to-installed-Android loopback MCP QA. Credentials remain private, never logged."""
import os,subprocess,time,json,urllib.request,urllib.error,sys
from pathlib import Path
pid=subprocess.check_output(['pgrep','-f','^zygote64$'],text=True).splitlines()[0]
env=dict(os.environ)
for item in Path('/proc',pid,'environ').read_bytes().split(b'\0'):
    if b'=' not in item:continue
    k,v=item.split(b'=',1)
    if k.startswith(b'ANDROID_') or k in (b'BOOTCLASSPATH',b'DEX2OATBOOTCLASSPATH',b'SYSTEMSERVERCLASSPATH'):env[k.decode()]=v.decode()
env['PATH']='/system/bin:/system/xbin:/vendor/bin'
prefix=['/usr/sbin/chroot','/proc/1/root','/system/bin/']
path='/data/user/0/com.thepit.zeddybase.standalone.pet/files/pit-qa-session.json'
p=subprocess.Popen([prefix[0],prefix[1],prefix[2]+'am','instrument','-w','-r','-e','pitQa','true','com.thepit.zeddybase.standalone.pet.test/com.thepit.zeddycompanion.StandaloneSmoke'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
try:
    session=None
    for i in range(100):
        if p.poll() is not None:raise RuntimeError('Instrumentation ended before PIT session')
        r=subprocess.run([prefix[0],prefix[1],prefix[2]+'cat',path],capture_output=True,text=True)
        if r.returncode==0:
            try:session=json.loads(r.stdout);break
            except ValueError:pass
        time.sleep(.25)
    assert session and session.get('enabled'), 'No app-issued session'
    u=session['url'];token=session['token']
    def rpc(method,params=None,auth=True):
        b=json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params or {})).encode()
        h={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
        if auth:h['Authorization']='Bearer '+token
        req=urllib.request.Request(u,data=b,headers=h)
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=8) as r:return json.load(r)['result']
    try:rpc('tools/list',auth=False);raise AssertionError('Unauthenticated call accepted')
    except urllib.error.HTTPError as e:assert e.code==401
    assert rpc('initialize')['protocolVersion']=='2025-03-26'
    names={x['name'] for x in rpc('tools/list')['tools']}
    assert {'status','xray_history','release_preview','rollback_list','exam_recovery_preview','propose_control'}<=names
    assert 'wipe_confirm' not in names and 'engine_execute' not in names
    try:rpc('tools/call',dict(name='wipe_confirm',arguments={}));raise AssertionError('Remote wipe exposed')
    except urllib.error.HTTPError as e:assert e.code==400
    def call(name,args={}):
        return json.loads(rpc('tools/call',dict(name=name,arguments=args))['content'][0]['text'])
    status=call('status')['data'];assert status['unborn'] and not status['training_enabled'] and not status['released']
    client=json.loads(subprocess.check_output([sys.executable,str(Path(__file__).with_name('assistant_client.py')),'--url',u,'call','status'],env=dict(os.environ,ZEDDY_MCP_TOKEN=token),text=True))
    assert json.loads(client['content'][0]['text'])['data']['unborn']
    for name in ('run_report','xray_history','rollback_list','exam_recovery_preview','queue_info','draft','sequence_status'):
        a={'phase':'pre'} if name=='run_report' else {}
        assert call(name,a)['ok'],name
    for op in ('start','release','rollback_recover','exam_recover'):
        v=call('propose_control',dict(action=op.replace('_','-'),arguments={}))
        assert v['ok'] and not v['data']['executed']
    v=call('propose_control',dict(action='sequence-hold',arguments={}))
    assert v['ok'] and not v['data']['executed']
    print('PIT MCP PASS: real app listener, authentication, read-only status/report/X-ray/recovery/queue, owner-reviewed proposals, no execute/wipe tools; training locked',flush=True)
    out=p.communicate(timeout=60)[0];print(out,end='')
    assert 'INSTRUMENTATION_CODE: -1' in out and 'stream=PASS:' in out,out
finally:
    if p.poll() is None:p.terminate()
    subprocess.run([prefix[0],prefix[1],prefix[2]+'rm','-f',path],capture_output=True)
