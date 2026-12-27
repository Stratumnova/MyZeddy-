"""No trainer invocation: mock owner actions and publish only inside disposable copies."""
import json,os,sys,tempfile,shutil,time,subprocess,types
from pathlib import Path
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'bridge'))
import companion as c,live_control as lc
def refuse(f):
    try:f()
    except (ValueError,OSError):return
    raise AssertionError('expected refusal')
with tempfile.TemporaryDirectory(prefix='zb-app-live-fixture-') as d:
    p=Path(d);root=p/'repo';root.mkdir();state=p/'app';state.mkdir()
    eng=root/'z111/engine';eng.mkdir(parents=True)
    cfg=dict(run_id='fixture',run_dir=str(p/'fixture'),lessons=100,curriculum_file='plan.json',stop_at=100)
    (eng/'r12-run.json').write_text(json.dumps(cfg))
    (eng/'z111-settings.json').write_text('{}')
    calls=[];status=dict(last_save=25,running=False,unconfirmed=0,waiting_before_sleep=None,stop_request=None,growth_pause=None)
    def run(argv,**kw):
        calls.append(argv)
        if argv[0]=='git':return types.SimpleNamespace(returncode=0,stdout='fixture-head\n',stderr='')
        return types.SimpleNamespace(returncode=0,stdout=json.dumps(status) if argv[-1]=='status' else 'mock accepted',stderr='')
    e=lc.Engine(root,state,run)
    x=e.preview('start',{});assert not x['authorized'];refuse(lambda:e.execute('start',{},x['approval']))
    assert all(a[-1]!='start' for a in calls)
    gate=state/lc.GATE;gate.write_text(json.dumps(dict(schema='zeddy-app-authorization-v1',app='0.4',run='fixture',engine_commit='fixture-head',expires_unix=time.time()+60,permissions=['launch','control','developer'])));gate.chmod(0o600)
    x=e.preview('start',{});assert x['authorized']
    refuse(lambda:e.execute('start',{},'wrong'))
    status['last_save']=50;refuse(lambda:e.execute('start',{},x['approval']))
    assert all(a[-1]!='start' for a in calls)
    x=e.preview('start',{});e.execute('start',{},x['approval']);assert any(a[-1]=='start' for a in calls)
    status['running']=True;x=e.preview('stop',{});e.execute('stop',{},x['approval']);assert any(a[-1]=='stop' for a in calls)
    status['running']=False;status['waiting_before_sleep']=100
    refuse(lambda:e.preview('stop-at',{'step':75}))
    refuse(lambda:e.preview('anything',{}))
    gate.chmod(0o644);assert not e.available('launch')
    print('PASS authorization absent, stale, permissions, mock owner routing, stop and pre-Sleep bounds; no trainer invoked')
# Exercise actual engine release transaction on a copy in a fresh Python process.
with tempfile.TemporaryDirectory(prefix='zb-app-release-fixture-') as d:
    p=Path(d);root=p/'engine-copy'
    shutil.copytree(c.ROOT,root,ignore=shutil.ignore_patterns('.git','records','release','archive','__pycache__','.release*','*.apk'))
    code=r"""
import sys,json,hashlib
from pathlib import Path
root=Path(sys.argv[1]);sys.path[:0]=[str(root/'z111/engine'),str(root),sys.argv[2]]
import release_curriculum as rc,make_release_audit as mra,engine_release as er
import curriculum_policy as cp
cfg=json.loads((root/rc.RUN_FILE).read_text());cfg['run_dir']=str(root.parent/'zeddybase');(root/rc.RUN_FILE).write_bytes(rc.run_bytes(cfg))
(root/mra.MANIFEST).write_bytes(mra.manifest_bytes(rc.E,root))
# Import-free exact reconstruction of approved Set 1.
def preview(root):
    return [[k,q+('' if i<50 else '.' if i<90 else ' .'),a+('' if i<50 else '.' if i<90 else ' .')] for i,(k,q,a) in enumerate(json.loads((root/'z111/curriculum/sets/set1.json').read_text()))]
rows=preview(root);h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
evidence=dict(config_sha=h(root/rc.RUN_FILE),settings_sha=h(root/rc.SETTINGS_FILE))
entry=dict(id='fixture',exam_file='z111/exam/sets/set1-exam.json')
try:er.release(root,rows[:-1],entry,evidence,True,preview)
except ValueError:pass
else:raise AssertionError('wrong size accepted')
assert h(root/rc.RUN_FILE)==evidence['config_sha']
r=er.release(root,rows,entry,evidence,True,preview)
assert r['seed']==0 and r['stop_share']==.5 and r['space_share']==.055 and not r['launched']
st=json.loads((root/rc.SETTINGS_FILE).read_bytes());assert len(st['changes'])==1 and st['watch_keys']==[]
assert (root/mra.MANIFEST).read_bytes()==mra.manifest_bytes(rc.E,root)
assert not Path(cfg['run_dir']).exists()
assert json.loads((root/r['plan']).read_bytes())==rows
try:er.release(root,rows,entry,evidence,True,preview)
except ValueError:pass
else:raise AssertionError('duplicate release accepted')
print('PASS atomic Seed 0 fixture release, settings, manifest, exact 100 rows, stale refusal and no run folder')
# Hand-construct a model and serialize only; not a single lesson or optimizer update.
import numpy as np
import trainer_candidate as tc,read_brain as rb,live_control as lc,exchange as ex
from types import SimpleNamespace
run=Path(cfg['run_dir']);run.mkdir()
t=tc.Trainer();t.meta['data_hash']=tc.RUN['curriculum_sha256']
for key in ('d:65:66','d:66:256'):
    t.model.params[key]=np.array([.25]);t.opt.m[key]=np.zeros(1);t.opt.v[key]=np.zeros(1)
parent=None
for step in (0,25,50,75,100):
    t.meta['step']=step;t.meta['absolute_lesson_step']=step;t.opt.step=step
    t.meta['mailbox_report']=dict(step=step,weights=2,intervene=0)
    parent=t.save(run,parent)
out=rb.inspect(root,'brain',{'offset':0});assert out['weights']==2 and out['step']==100
out=rb.inspect(root,'talk',{'question':'fixture-probe-A'});assert out['hex']=='42' and out['eos'] and not out['truncated']
sealed,_,_=cp.load_catalog(root)
try:rb.inspect(root,'talk',{'question':next(iter(sealed))})
except ValueError:pass
else:raise AssertionError('sealed question inference permitted')
print('PASS committed brain scan and real learned EOS inference on hand-constructed weights; sealed prompts refused')
cfg=json.loads((root/rc.RUN_FILE).read_bytes())
status=dict(last_save=100,running=False,unconfirmed=0,waiting_before_sleep=None,stop_request=None,growth_pause=None)
def mock(argv,**kw):return SimpleNamespace(returncode=0,stdout=json.dumps(status),stderr='')
e=lc.Engine(root,root.parent/'mock-state',mock)
try:e.exam_boundary()
except ValueError:pass
else:raise AssertionError('missing exam accepted')
exam=cfg['g1_exams'][-1];doc=json.loads((root/exam).read_bytes());subjects={}
for item in doc['items']:
    v=subjects.setdefault(item['subject'],dict(n=0,free=0));v['n']+=1;v['free']+=1
out_dir=run.with_name(run.name+'-exam');out_dir.mkdir()
report=dict(step=100,report_version=2,administrations=[dict(file=exam,administration='set1',content_sha256=h(root/exam),items=len(doc['items']))],packets={'set1':subjects})
p=out_dir/'exam-g1-00100.json';p.write_text(json.dumps(report))
review=e.exam_boundary();assert review['passed']
evidence=e.evidence(status);evidence['joint_sha']=review['checkpoint_sha'];evidence['exam_report_sha']=review['report_sha']
new=[['manual','fixture-followup-%03d'%i,'answer'] for i in range(100)]
r=er.release(root,new,dict(id='fixture-second',exam_file=exam),evidence,False,preview)
assert r['lessons']==200 and not r['launched']
assert json.loads((root/r['plan']).read_bytes())==rows+new and h(run/'joint-00100.json')==review['checkpoint_sha']
print('PASS completed-set review, missing-exam refusal and actual atomic continuation on serialized fixture; checkpoint unchanged')

"""
    r=subprocess.run([sys.executable,'-B','-c',code,str(root),str(base/'bridge')],capture_output=True,text=True,timeout=30)
    print(r.stdout,end='');assert r.returncode==0,r.stderr
