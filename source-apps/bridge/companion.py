#!/usr/bin/env python3
"""Local companion bridge: read-only engine status and independent drafts. No live controls."""
import base64,fcntl,json,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path('/var/local/pit/lab/zeddybase')
STATE=Path('/var/local/pit/control/zeddybase-companion')
sys.path[:0]=[str(Path(__file__).resolve().parent),str(ROOT/'z111/engine'),str(ROOT)]
import curriculum_policy as cp
import exchange as ex
import queue_plan as qp
import live_control as lc
import engine_release as er
import read_brain as rb
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def preview(root=ROOT):
    rows=load(root/'z111/curriculum/sets/set1.json')
    if len(rows)!=100 or any(q!=a for _,q,a in rows): raise ValueError('Original Set 1 changed; review required.')
    out=[[k,q+('' if i<50 else '.' if i<90 else ' .'),a+('' if i<50 else '.' if i<90 else ' .')] for i,(k,q,a) in enumerate(rows)]
    cp.validate(out,root,['z111/exam/sets/set1-exam.json'])
    return out
def atomic(path,obj):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode='w',encoding='utf-8') as f:
        tmp=Path(f.name);os.fchmod(f.fileno(),0o600);json.dump(obj,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
    try: os.replace(tmp,path)
    finally: tmp.unlink(missing_ok=True)
def snapshot(root,state_dir=STATE):
    cfg=load(root/'z111/engine/r12-run.json'); settings=load(root/'z111/engine/z111-settings.json')
    r=subprocess.run([sys.executable,'-I','z111/engine/owner.py','status'],cwd=root,capture_output=True,text=True,timeout=15)
    if r.returncode: raise ValueError('Engine status unavailable; no action attempted.')
    s=json.loads(r.stdout);j=s.get('last_save');released=bool(cfg.get('curriculum_file'))
    weights=sleeps=0 if j is None else None
    if j is not None:
        import numpy as np
        run=Path(cfg['run_dir']);marker=run/f'joint-{j:05d}.json';m=load(marker)
        neural=run/m['checkpoint']
        if m['run_id']!=cfg['run_id'] or Path(m['checkpoint']).name!=m['checkpoint'] or neural.is_symlink() or ex.sha(neural)!=m['neural_sha']:raise ValueError('Latest committed brain failed integrity verification.')
        with np.load(neural,allow_pickle=False) as z:
            meta=json.loads(str(z['meta'].item()))
            if meta['step']!=j:raise ValueError('Latest save identity mismatch.')
            weights=sum(k.startswith(('d:','i:','r:','o:')) for k in z.files);sleeps=meta.get('sleep_cycles',0)
    return dict(run=cfg['run_id'],seed=settings['seed'] if released else None,planned_seed=0 if not released else None,unborn=j is None,released=released,lessons=s['lessons'],saved=j,running=s['running'],unconfirmed=s['unconfirmed'],waiting_sleep=s.get('waiting_before_sleep'),presleep_pause=s.get('presleep_pause'),growth_pause=bool(s.get('growth_pause')),stop_waiting=bool(s.get('stop_request')),stop_at=s.get('stop_at'),share_mode=settings['share_mode'],stop_share=settings['stop_share'] if released else None,space_share=settings['space_share'] if released else None,planned_stop=.5 if not released else None,planned_space=.055 if not released else None,sleeps=sleeps,weights=weights,training_enabled=lc.Engine(root,state_dir).available('launch'),control_enabled=lc.Engine(root,state_dir).available('control'),release_enabled=lc.Engine(root,state_dir).available('release'),developer_enabled=lc.Engine(root,state_dir).available('developer'),hold_reason='Owner authorization required. No training or engine writes without it.',reference_available=False)
def validate(rows,root,queued=()):
    if not rows: raise ValueError('Add lessons first.')
    old=ex.history(root)
    r=cp.validate(old+list(queued)+rows,root)
    return dict(count=len(rows),complete_packets=len(rows)//25,complete_set=len(rows)==100,repeats=r['repeated_identical'],exams_checked=r['exams_catalogued'])
def dispatch(action,args,root=ROOT,state_dir=STATE):
    if action=='status': return snapshot(root,state_dir)
    engine=lc.Engine(root,state_dir)
    if action in ('brain','talk'):return rb.inspect(root,action,args)
    if action=='engine-exams':return dict(exams=engine.exams())
    if action=='engine-boundary':return engine.exam_boundary()
    if action=='engine-preview':return engine.preview(args['action'],args.get('arguments',{}))
    if action=='engine-execute':return engine.execute(args['action'],args.get('arguments',{}),args.get('approval'))
    if action=='first-preview': return dict(rows=preview(root),released=False)
    if action=='run-report': return ex.report_md(root,snapshot(root,state_dir),args.get('phase'))
    if action not in ('draft','draft-add','draft-delete','draft-first','draft-check','developer','draft-export','import-check','draft-import','generate-check','draft-generate','queue-info','queue-preview','queue-add','queue-check','queue-get','queue-export','queue-remove','queue-move','queue-mode','queue-hold','queue-assign-exam','release-preview','release-execute'): raise ValueError('Operation unavailable in preview. No engine changes permitted.')
    state_dir.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (state_dir/'draft.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        p=state_dir/'draft.json';v=load(p) if p.exists() else dict(rows=[],developer=False,title='My next set')
        if not isinstance(v,dict) or not isinstance(v.get('rows'),list) or len(v['rows'])>100: raise ValueError('Invalid draft.')
        if action in ('release-preview','release-execute'):
            qp.check(v,root);e=qp.queue(v)[0];cfg=engine.cfg();s=engine.status()
            if s.get('running') or s.get('unconfirmed') or s.get('waiting_before_sleep') is not None or s.get('stop_request') or s.get('growth_pause'):raise ValueError('Resolve the current trainer intervention before release.')
            birth=not cfg.get('curriculum_file')
            if not birth and s.get('last_save')!=cfg['lessons']:raise ValueError('Finish the current set before releasing another.')
            exam=e.get('exam_file') or ('z111/exam/sets/set1-exam.json' if birth else None)
            if exam not in [x['id'] for x in engine.exams()]:raise ValueError('Choose a catalogued sealed exam.')
            e=dict(e,exam_file=exam)
            evidence=engine.evidence(s)
            if not birth:
                review=engine.exam_boundary();evidence.update(joint_sha=review['checkpoint_sha'],exam_report_sha=review['report_sha'],exam_passed=review['passed'])
            token=lc.digest(dict(entry=e,evidence=evidence,birth=birth))
            if action=='release-preview':return dict(approval=token,authorized=engine.available('release'),birth=birth,exam=exam,lessons=cfg['lessons']+100,exam_passed=evidence.get('exam_passed'),rows=e['rows'])
            engine.gate('release')
            if args.get('approval')!=token:raise ValueError('Release approval stale. Review again.')
            if not birth and evidence['exam_passed'] is False and args.get('accept_failed_exam') is not True:raise ValueError('Exam did not pass. Manual risk acceptance required.')
            try:result=er.release(root,e['rows'],e,evidence,birth,preview)
            except Exception as exc:raise ValueError('Release refused: '+str(exc)) from exc
            v.setdefault('released_queue',[]).append(dict(entry=e,result=result));qp.queue(v).pop(0);v['queue_anchor']=qp.anchor(root);v['queue_held']=True;atomic(p,v)
            return result
        if action=='queue-assign-exam':
            e=qp.queue(v)[qp.pos(qp.queue(v),args.get('id'))];exam=args.get('exam')
            if exam not in [x['id'] for x in engine.exams()]:raise ValueError('Unknown sealed exam.')
            if qp.anchor(root)['base']==0 and e is qp.queue(v)[0] and exam!='z111/exam/sets/set1-exam.json':raise ValueError('Birth exam is fixed.')
            e.update(exam_file=exam,exam=Path(exam).name);atomic(p,v);return v
        if action.startswith('queue-'):
            result,changed=qp.apply(action,args,v,root,preview)
            if changed:atomic(p,v)
            return result
        queued=qp.rows(v)
        if action=='draft': return v
        if action=='draft-check': return validate(v['rows'],root,queued)
        if action=='draft-export': return dict(filename='Zeddy-Lessons.md',markdown=ex.pack_md(v['rows']))
        if action in ('import-check','draft-import'):
            rows=ex.parse_pack(args.get('markdown'))
            if len(v['rows'])+len(rows)>100: raise ValueError('Import exceeds remaining set capacity.')
            report=validate(v['rows']+rows,root,queued)
            import hashlib
            digest=hashlib.sha256(args['markdown'].encode()).hexdigest()
            if action=='import-check': return dict(rows=rows,count=len(rows),validation=report,sha256=digest)
            if args.get('approved_sha256')!=digest: raise ValueError('Import not approved; preview the file first.')
            v['rows'].extend(rows);atomic(p,v);return v
        if action in ('generate-check','draft-generate'):
            rows,report=ex.generate(root,v['rows'],args.get('count'),args.get('bytes'),args.get('style'),queued)
            import hashlib
            digest=hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
            if action=='generate-check': return dict(rows=rows,validation=report,sha256=digest)
            # Recreate and recheck under the same draft lock. Bind approval to exact preview hash.
            if args.get('approved_sha256')!=digest: raise ValueError('Generated rows differ from approved preview; check again.')
            v['rows'].extend(rows);atomic(p,v);return v
        if action=='developer':
            if type(args.get('enabled')) is not bool: raise ValueError('Expected true or false.')
            v['developer']=args['enabled']
        elif action=='draft-first':
            if v['rows'] and args.get('replace') is not True: raise ValueError('Confirm replacing the existing draft.')
            if load(root/'z111/engine/r12-run.json').get('curriculum_file'): raise ValueError('Set 1 preview is only for a fresh unreleased model.')
            if qp.queue(v): raise ValueError('The first set is already queued. Restore it from the queue if needed.')
            v.update(rows=preview(root),title='First characters')
        elif action=='draft-add':
            if len(v['rows'])>=100: raise ValueError('Set already has 100 lessons. Review it first.')
            q,a,k=args.get('question'),args.get('answer'),args.get('kind')
            if type(q) is not str or type(a) is not str or not q or not a: raise ValueError('Enter a non-empty question and answer.')
            if len(q.encode())>4096 or len(a.encode())>4096: raise ValueError('Draft entry exceeds app input limit.')
            if k not in ('1b-solo','manual'): raise ValueError('Choose Copy or Question and answer.')
            if k=='1b-solo':
                if q!=a or len(q)!=1: raise ValueError('Copy mode requires one character and the exact same answer. For longer copies use question and answer.')
                k={1:'1b-solo',2:'stranger2-2b',3:'stranger-3b',4:'stranger-4b'}[len(q.encode())]
            row=[k,q,a];validate(v['rows']+[row],root,queued);v['rows'].append(row)
        elif action=='draft-delete':
            i=args.get('index')
            if type(i) is not int or not 0<=i<len(v['rows']): raise ValueError('Choose an existing lesson.')
            v['rows'].pop(i)
        atomic(p,v);return v
def main():
    try:
        if len(sys.argv) not in (2,3): raise ValueError('Expected action and optional encoded JSON.')
        a=json.loads(sys.stdin.buffer.read(524289).decode()) if len(sys.argv)==3 and sys.argv[2]=='--stdin' else json.loads(base64.urlsafe_b64decode(sys.argv[2]).decode()) if len(sys.argv)==3 else {}
        if type(a) is not dict: raise ValueError('Arguments must be an object.')
        print(json.dumps(dict(ok=True,data=dispatch(sys.argv[1],a)),ensure_ascii=False))
    except (ValueError,OSError,subprocess.SubprocessError,KeyError,TypeError,IndexError,RuntimeError) as e:
        print(json.dumps(dict(ok=False,error=str(e)),ensure_ascii=False));raise SystemExit(1)
if __name__=='__main__': main()
