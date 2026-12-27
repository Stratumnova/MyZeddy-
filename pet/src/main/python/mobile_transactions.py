"""Owner-confirmed transaction previews and apply/recovery. No training or assistant mutation."""
from pathlib import Path
import hashlib,json
import mobile_control as mc
import mobile_sequence as seq

def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def request(base,root,state,action,a):
    import rollback as rb,run_control as rc,release_journal as rj
    from mobile_exam import admin
    base=Path(base);root=Path(root);e=mc.build_engine(root,state);cfg=e.cfg();run=Path(cfg['run_dir'])
    if rb.REPO!=root or run!=root/'runs'/cfg['run_id']:raise ValueError('Wrong portable run identity.')
    s=e.status()
    if s['running'] or s['unconfirmed'] or mc.busy(base) or (base/mc.TICKET).exists():raise ValueError('Stop and wait for the trainer before this operation.')
    ed=root/'z111/engine'
    def rb_review():
        v=rb.status()
        arch=run.with_name(run.name+'-rollbacks')
        journals={}
        for item in v['unfinished']:
            p=arch/item['id']/'JOURNAL.json'
            journals[item['id']]=rc.digest(p) if p.is_file() and not p.is_symlink() else None
        return dict(run=cfg['run_id'],config=rc.digest(ed/'r12-run.json'),settings=rc.digest(ed/'z111-settings.json'),unfinished=v['unfinished'],journals=journals)
    def exam_review():
        ea=admin(root);steps=[n for n in rc.joint_steps(run) if n>0 and n%100==0]
        res=[ea.verify(root,n) for n in steps]
        return dict(run=cfg['run_id'],config=rc.digest(ed/'r12-run.json'),evidence=res)
    if action in ('rollback-list','rollback-preview','rollback-status','rollback-recovery-preview','exam-recovery-preview'):
        with rj.Lock(ed,shared=True):
            if action=='rollback-list':
                return rb.listing() if rc.joint_steps(run) else dict(saves=[],tip=None,unfinished_rollback=bool(rc.rollback_problem(run)))
            if action=='rollback-status':return rb.status()
            if action=='rollback-preview':
                plan,token=rb.build_plan(a.get('step'))
                # Never export private diagnostics, only the exact archive plan.
                return dict(plan=plan,digest=token,apply_enabled=e.available('developer'))
            review=rb_review() if action=='rollback-recovery-preview' else exam_review()
            needed=bool(review.get('unfinished',[])) if action=='rollback-recovery-preview' else any(not x['ok'] for x in review['evidence'])
            return dict(review=review,approval=digest(review),authorized=needed and e.available('developer'))
    e.gate('developer')
    if a.get('confirm') is not True:raise ValueError('Explicit local owner confirmation required.')
    if action=='rollback-apply':
        plan,token=rb.build_plan(a.get('step'))
        if a.get('approval')!=token:raise ValueError('Rollback approval stale; review again.')
        seq.hold(base,'Owner approved rollback; automatic progression held.')
        return rb.apply(a['step'],token)
    if action=='rollback-recover':
        review=rb_review()
        if not review['unfinished'] or a.get('approval')!=digest(review):raise ValueError('Rollback recovery review stale or unnecessary.')
        seq.hold(base,'Owner approved rollback recovery; automatic progression held.')
        return rb.recover()
    if action=='exam-recover':
        review=exam_review()
        if not any(not x['ok'] for x in review['evidence']) or a.get('approval')!=digest(review):raise ValueError('Exam recovery review stale or unnecessary.')
        seq.hold(base,'Owner approved exam recovery; automatic progression held.')
        r=admin(root).recover(root)
        # Return only aggregate publication status; no raw content.
        return dict(ok=r['ok'],results=[dict(step=x['step'],state=x['state'],already=x['already']) for x in r['results']])
    raise ValueError('Unknown transaction operation.')
