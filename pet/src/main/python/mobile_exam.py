"""The mobile adapter uses the engine's committed v3 exam evidence; never returns private diagnostics."""
from pathlib import Path
import sys,json,hashlib,importlib.util

def admin(root):
    root=Path(root).resolve()
    p=root/'z111/exam/exam_admin.py'
    s=importlib.util.spec_from_file_location('portable_exam_admin',p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def read(root,step):
    root=Path(root);a=admin(root)
    v=a.verify(root,step)
    if not v['ok']:return dict(step=step,available=False,state=v['state'],reason=v['reason'])
    cfg=json.loads((root/'z111/engine/r12-run.json').read_bytes())
    rd=Path(cfg['run_dir']);out=rd.with_name(rd.name+'-exam')
    marker=out/f'admin-{step:05d}.json';report=out/f'exam-g1-{step:05d}.json'
    mb=marker.read_bytes();rb=report.read_bytes();m=json.loads(mb);r=json.loads(rb)
    sha=lambda b:hashlib.sha256(b).hexdigest()
    if m.get('state')!='committed' or m.get('identity_sha256')!=v['identity_sha256'] or m.get('files',{}).get('json')!=sha(rb) or r.get('identity_sha256')!=v['identity_sha256'] or r.get('report_version')!=a.VERSION or r.get('step')!=step:
        raise ValueError('Exam publication changed; verify again.')
    expected=a.scheduled(cfg,step);admins=r.get('administrations',[])
    if [x.get('file') for x in admins]!=expected or not admins:raise ValueError('Exam schedule mismatch.')
    schedules=m['identity']['schedule']
    if any(x.get('content_sha256')!=y['sha256'] or x.get('file')!=y['file'] for x,y in zip(admins,schedules)) or len(admins)!=len(schedules):raise ValueError('Exam content changed.')
    packets={};results=[]
    for x in admins:
        k=x['administration'];p=r.get('packets',{}).get(k)
        if not isinstance(p,dict) or not p:raise ValueError('Exam subject counts missing.')
        agg={}
        for name,counts in p.items():
            z={metric:counts[metric] for metric in ('n','free','forced','first','stop')}
            n=z['n']
            if type(n) is not int or n<=0 or any(type(z[k]) is not int or not 0<=z[k]<=n for k in ('free','forced','first','stop')):raise ValueError('Invalid exam counts.')
            agg[name]=z
        if sum(z['n'] for z in agg.values())!=x['items']:raise ValueError('Exam item count mismatch.')
        packets[k]=agg
        results=[dict(n=z['n'],free=z['free'],passed=z['free']*100>=65*z['n']) for z in agg.values()]
    if marker.read_bytes()!=mb or report.read_bytes()!=rb:raise ValueError('Exam publication changed during review.')
    return dict(step=step,available=True,state='committed',exam_ready=True,passed=all(x['passed'] for x in results),subjects=results,packets=packets,checkpoint_sha=m['identity']['joint_sha'],report_sha=sha(rb),identity_sha256=v['identity_sha256'])

def boundary(engine):
    cfg=engine.cfg();s=engine.status();step=s.get('last_save')
    if s.get('running') or s.get('unconfirmed') or s.get('waiting_before_sleep') is not None or s.get('stop_request') or s.get('growth_pause') or not step or step!=cfg['lessons'] or step%100:
        raise ValueError('Current set has not reached an idle committed 100-lesson boundary.')
    r=read(engine.root,step)
    if not r['available']:raise ValueError('Awaiting verified examination: '+r['reason'])
    return r
