"""Owner-bound optional sequence; manual review default. No automatic start until exam recovery audited."""
from pathlib import Path
import json,hashlib,time
import mobile_control as mc
SEQUENCE_READY=False  # Flip only after independent exam recovery and Android sequence audit.
NAME='android-sequence.json'
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def bound_entries(v):
    import queue_plan as qp
    return [dict(id=e['id'],sha256=e['sha256'],exam=e.get('exam_file')) for e in qp.queue(v)]
def status(base):
    p=Path(base)/NAME
    return mc.load(p) if p.is_file() else dict(armed=False,reason='Manual review default.')
def hold(base,reason='Owner hold requested.'):
    import run_control as rc
    base=Path(base);old=status(base);old.update(armed=False,reason=reason,time=mc.now())
    rc.write_atomic(base/NAME,old);return old
def preview(root,state):
    import queue_plan as qp,live_control as lc,run_control as rc
    root=Path(root);state=Path(state);e=mc.build_engine(root,state);cfg=e.cfg();s=e.status()
    if not cfg.get('curriculum_file') or cfg['stop_at']!=cfg['lessons']:raise ValueError('Release the current complete set with its normal stop point first.')
    if s['running'] or s['unconfirmed'] or s['waiting_before_sleep'] is not None or s['stop_request'] or s['growth_pause']:raise ValueError('Resolve current intervention first.')
    if s['last_save'] is not None and s['last_save']>=cfg['lessons']:raise ValueError('Release the next set before arming a sequence.')
    draft=mc.load(state/'draft.json');qp.check(draft,root)
    q=bound_entries(draft);catalog={x['id'] for x in e.exams()}
    if not 1<=len(q)<=3:raise ValueError('One current set plus up to three further sets (four total).')
    if any(x['exam'] not in catalog for x in q):raise ValueError('Assign a sealed exam to each queued set.')
    if draft.get('queue_mode')!='sequence':raise ValueError('Explicitly choose sequential mode first.')
    p=dict(run=cfg['run_id'],plan_sha=cfg['curriculum_sha256'],config_sha=rc.digest(root/'z111/engine/r12-run.json'),
        settings_sha=rc.digest(root/'z111/engine/z111-settings.json'),base=cfg['lessons'],save=s['last_save'],remaining=q)
    return dict(plan=p,approval=digest(p),authorized=bool(SEQUENCE_READY and e.available('launch') and e.available('release')),
        explanation='One current set plus these exact queued sets. Stops on failed or missing exam, stop/hold, pause, changed queue or settings. No automatic retry.')
def arm(root,state,approval):
    import run_control as rc
    p=preview(root,state)
    if not p['authorized'] or approval!=p['approval']:raise ValueError('Sequence authorization closed or review stale.')
    base=Path(root).parent;v=dict(armed=True,sequence_id=p['approval'],**p['plan'],time=mc.now())
    rc.write_atomic(base/NAME,v);return v
def decision(v,cfg,s,entries,exam,normal_end,config_sha,settings_sha):
    """Pure fail-closed predicate, exercised with fixtures without learning."""
    if not v.get('armed'):return 'not armed'
    if not normal_end:return 'run interrupted'
    if not entries:return 'sequence complete'
    if entries!=v.get('remaining'):return 'queue changed'
    if cfg.get('run_id')!=v.get('run') or cfg.get('curriculum_sha256')!=v.get('plan_sha') or config_sha!=v.get('config_sha') or settings_sha!=v.get('settings_sha'):return 'plan/settings changed'
    if s.get('running') or s.get('unconfirmed') or s.get('waiting_before_sleep') is not None or s.get('stop_request') or s.get('growth_pause'):return 'intervention pending'
    if s.get('last_save')!=cfg.get('lessons') or cfg.get('stop_at')!=cfg.get('lessons'):return 'not at released set boundary'
    if not exam or exam.get('step')!=cfg.get('lessons') or exam.get('passed') is not True:return 'exam missing or failed'
    return 'advance'
def advance(base,normal_end):
    """Called only by the foreground worker after releasing its writer/release locks.
    Never reachable from HTTP/IPC actions; runs only after owner arm and exam audit gate.
    """
    from portable_bridge import api_lock,_request,init
    import run_control as rc
    base=Path(base)
    with api_lock(base):
        v=status(base)
        if not v.get('armed'):return False
        if not SEQUENCE_READY or not mc.FINAL_LAUNCH_APPROVED:hold(base,'Sequence launch audit gate closed.');return False
        try:
            root=init(base);state=base/'companion';e=mc.build_engine(root,state);e.gate('launch');e.gate('release')
            cfg=e.cfg();s=e.status();entries=bound_entries(mc.load(state/'draft.json'))
            exam=e.exam_boundary() if normal_end else None
            why=decision(v,cfg,s,entries,exam,normal_end,rc.digest(root/'z111/engine/r12-run.json'),rc.digest(root/'z111/engine/z111-settings.json'))
            if why!='advance':hold(base,why);return False
            def call(route,**a):
                r=json.loads(_request(str(base),route,json.dumps(a)))
                if not r['ok']:raise ValueError(r['error'])
                return r['data']
            p=call('release-preview')
            if not p.get('authorized') or p.get('exam_passed') is not True:raise ValueError('Next release not approved by boundary checks.')
            call('release-execute',approval=p['approval'],accept_failed_exam=False)
            cfg=e.cfg();v.update(plan_sha=cfg['curriculum_sha256'],config_sha=rc.digest(root/'z111/engine/r12-run.json'),
                settings_sha=rc.digest(root/'z111/engine/z111-settings.json'),remaining=entries[1:],base=cfg['lessons'])
            rc.write_atomic(base/NAME,v)
            p=call('engine-preview',action='start',arguments={})
            call('engine-execute',action='start',arguments={},approval=p['approval'])
            t=mc.load(base/mc.TICKET);t['sequence_id']=v['sequence_id'];rc.write_atomic(base/mc.TICKET,t)
            return True
        except Exception as exc:
            # Never retry/release more after an interruption. A successfully released set remains stopped.
            hold(base,'Automatic continuation held: '+str(exc)[:240])
            if not mc.busy(base):mc.cancel_pending(base)
            return False
