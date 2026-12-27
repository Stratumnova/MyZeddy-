"""Android platform adapter. Research engine math and caps are not modified.
Manual release and launch are compiled available after the Seed 0 audit; owner authorization is still mandatory.
"""
from pathlib import Path
import json, os, time, secrets, fcntl, hashlib, sys
FINAL_LAUNCH_APPROVED = True  # Owner approved manual Seed 0; no automatic authorization or launch.
ENGINE_ORIGIN = '5c1b71afd206704ac8c7588d919a9eb4c0b45493'
TICKET='android-launch.json'
def load(p):return json.loads(Path(p).read_bytes())
def now():return time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime())
def busy(base):
    p=Path(base)/'android-worker.lock'
    if not p.exists():return False
    with p.open('r+') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return True
        fcntl.flock(f,fcntl.LOCK_UN);return False
def status(root):
    import run_control as rc,proc_match as pm
    root=Path(root);base=root.parent;cfg=load(root/'z111/engine/r12-run.json');run=Path(cfg['run_dir'])
    if run != root/'runs'/cfg['run_id']:raise ValueError('Portable run path invalid.')
    ss=rc.joint_steps(run);active=busy(base);ticket=base/TICKET
    x=rc.read_started(run);confirmed=False
    try:t=load(ticket)
    except FileNotFoundError:t=None
    pending=t is not None
    if active and x and pending:
        confirmed=(x.get('launch_nonce')==t.get('nonce') and x.get('run_id')==run.name and
                   type(x.get('pid')) is int and x.get('pid_start') is not None and pm.start_time(x['pid'])==x['pid_start'])
    # The worker lock covers training, Sleep AND exam publication. Android may hide
    # another app process's /proc stat; that must never make a busy worker look idle.
    return dict(run=cfg['run_id'],lessons=cfg['lessons'],last_save=ss[-1] if ss else None,running=active,
      worker_active=active,launch_pending=pending,trainer_confirmed=confirmed,
      unconfirmed=int((active or pending) and not confirmed),exam_watcher=False,
      growth_pause=load(run/'owner-pause.json') if (run/'owner-pause.json').is_file() and not active else None,
      plan=cfg.get('curriculum_file'),stop_at=cfg['stop_at'],presleep_pause=rc.presleep_on(run),
      waiting_before_sleep=(rc.pending_presleep(run) or [None])[0],stop_request=rc.read_stop(run),
      trainer_started=x if confirmed else None)
def completion_status(root,cfg,s,exam_read=None):
    """Presentation-only completion gate, independent of learning and exam pass score."""
    step=s.get('last_save'); released=bool(cfg.get('curriculum_file'))
    boundary=released and step is not None and step==cfg['lessons'] and step>0 and step%100==0
    active=bool(s.get('worker_active',s.get('running'))); pending=bool(s.get('launch_pending',s.get('unconfirmed')))
    blocked=s.get('waiting_before_sleep') is not None or bool(s.get('stop_request') or s.get('growth_pause'))
    phase='unreleased' if not released else 'paused'
    ready=False;exam_state='not_due'
    if active:phase='finalizing_exam' if boundary and not blocked else ('training' if s.get('trainer_confirmed') else 'worker_active')
    elif pending:phase='launch_pending'
    elif s.get('waiting_before_sleep') is not None:phase='waiting_sleep'
    elif boundary and not blocked:
        if exam_read is None:
            from mobile_exam import read as exam_read
        try:
            evidence=exam_read(root,step)
            ready=bool(evidence.get('available') and evidence.get('state')=='committed')
            exam_state=evidence.get('state','unavailable')
        except (OSError,ValueError):exam_state='verification_error'
        phase='complete' if ready else 'exam_recovery_required'
    if boundary and (active or pending):exam_state='pending'
    return dict(run_phase=phase,run_complete=ready,exam_state=exam_state,at_set_boundary=boundary)

def build_engine(root,state):
    import live_control as lc
    class MobileEngine(getattr(sys.modules[__name__], "BASE_ENGINE", lc.Engine)):
        def status(self):return status(self.root)
        def head(self):return ENGINE_ORIGIN
        def exam_boundary(self):
            import mobile_exam
            return mobile_exam.boundary(self)
        def gate(self,permission):
            if not FINAL_LAUNCH_APPROVED:raise lc.Refused('Final Android launch authorization is closed. No training, release, or engine writes.')
            return super().gate(permission)
        def cmd(self,args,timeout=30,json_result=False):
            if args==['z111/engine/owner.py','status']:return self.status()
            if not args or args[0]!='z111/engine/owner.py':raise lc.Refused('No arbitrary shell or script execution.')
            return command(self,args[1:])
    return MobileEngine(root,state)
def command(engine,cmd):
    """Only called after fixed command and digest-bound approval checks in Engine.execute."""
    import run_control as rc,release_journal as rj,make_release_audit as mra,settings_policy as sp,share_policy as shares
    root=engine.root;base=root.parent;ed=root/'z111/engine';cfg=engine.cfg();run=Path(cfg['run_dir'])
    s=engine.status();action=cmd[0];ticket=base/TICKET
    if action=='start':
        why=rc.rollback_problem(run)
        if why:raise ValueError(why)
        from mobile_exam import admin
        why=admin(root).evidence_problem(root)
        if why:raise ValueError(why)
        if s['running'] or s['unconfirmed'] or ticket.exists():raise ValueError('A launch is already pending or active.')
        if not FINAL_LAUNCH_APPROVED:raise ValueError('Launch gate closed.')
        rc.write_atomic(ticket,dict(nonce=secrets.token_hex(24),run=run.name,config=rc.digest(ed/'r12-run.json'),
            settings=rc.digest(ed/'z111-settings.json'),time=now()))
        return 'Android foreground launch requested; running only after engine checks pass.'
    if action=='stop' and '--clear' not in cmd:
        if not s.get('trainer_confirmed') or s.get('last_save')==engine.cfg()['lessons']:raise ValueError('No confirmed Android trainer that can be stopped; wait for publication.')
        x=s['trainer_started']
        if '--now' in cmd:
            rc.write_atomic(base/'android-immediate-stop.json',dict(nonce=x['launch_nonce']))
            return 'Immediate stop requested before next lesson; unsaved work will replay.'
        if (run/rc.STOP).exists():raise ValueError('Stop already requested.')
        rc.write_atomic(run/rc.STOP,dict(operator='Zed',action='stop',run_id=run.name,pid=x['pid'],
            pid_start=x['pid_start'],request_id=secrets.token_hex(12),time=now()))
        return 'Stop requested at next committed 25-lesson save.'
    if s['running'] or s['unconfirmed']:raise ValueError('Stop the trainer and wait for exam review first.')
    with rj.Lock(ed):
        if rj.recover(ed,root)!='clean':raise ValueError('Release recovered; review again.')
        if engine.status()['unconfirmed'] or engine.status()['running']:raise ValueError('Trainer active.')
        if (root/mra.MANIFEST).read_bytes()!=mra.manifest_bytes(ed,root):raise ValueError('Engine integrity check failed.')
        cfg=engine.cfg();s=engine.status();waiting=rc.pending_presleep(run)
        why=rc.rollback_problem(run)
        if why:raise ValueError(why)
        if action=='stop' and cmd[1:]==['--clear']:
            if not (run/rc.STOP).exists():raise ValueError('No stop request.')
            rc.archive(run/rc.STOP,'owner-stop-cleared-'+str(time.time_ns())+'.json');return 'Stop request archived.'
        if action=='presleep':
            if cmd[1]=='on':
                run.mkdir(exist_ok=True);rc.write_atomic(run/rc.PRESLEEP,dict(operator='Zed',presleep=True,time=now()))
            else:(run/rc.PRESLEEP).unlink(missing_ok=True)
            return 'Pre-Sleep pause '+cmd[1]+'. Existing waiting Sleep stays waiting.'
        if action=='sleep':
            if not waiting:raise ValueError('No waiting Sleep.')
            step,marker=waiting;m=load(marker)
            rc.write_atomic(run/rc.APPROVAL,dict(operator='Zed',action='run_sleep',run_id=run.name,step=step,marker=marker.name,
                marker_sha256=rc.digest(marker),parent=m['parent'],time=now()))
            return 'Sleep approved. Start separately to run it.'
        if action=='stop-at':
            n=int(cmd[1]);why=rc.stop_at_problem(dict(cfg,stop_at=n))
            if why or n<(s['last_save'] or 0) or (waiting and n<waiting[0]):raise ValueError(why or 'Stop point below committed/waiting save.')
            cfg['stop_at']=n;files={'z111/engine/r12-run.json':(json.dumps(cfg,indent=2,ensure_ascii=False)+'\n').encode()}
        elif action in ('set','watch'):
            if waiting:raise ValueError('Settings bound to waiting Sleep.')
            st=engine.settings()
            if action=='set':
                name,raw=cmd[1:];old=st[name]
                if name in ('stop_share','space_share'):
                    new=float(raw);shares.check(dict(st,**{name:new}),load(root/cfg['curriculum_file']))
                else:new=sp.parse_int(name,raw)
                st[name]=new
            else:
                method,key=cmd[1:];name='watch_keys';old=list(st[name])
                if sp.watch_key_problem(key):raise ValueError('Invalid weight key.')
                if method=='add' and key not in st[name]:st[name].append(key)
                if method=='remove' and key in st[name]:st[name].remove(key)
                new=list(st[name])
            st['changes'].append(dict(time=now(),operator='Zed',name=name,old=old,new=new,at_save=s['last_save'] or 0))
            sp.validate(st);files={'z111/engine/z111-settings.json':(json.dumps(st,indent=2,ensure_ascii=False)+'\n').encode()}
        elif action=='grow':
            n=int(cmd[1]);req=load(run/'owner-pause.json')
            if n not in (50,200,500):raise ValueError('Invalid allowance.')
            rc.write_atomic(run/'owner-decision.json',dict(operator='Zed',action='allow_growth',request=req,amount=n));return 'Growth decision saved; start separately.'
        elif action=='prune':
            if waiting or s['last_save'] is None:raise ValueError('Requires a committed save and no waiting Sleep.')
            step=s['last_save'];rc.write_atomic(run/'owner-boundary-prune.json',dict(operator='Zed',action='prune',run_id=run.name,step=step,
                checkpoint_sha256=rc.digest(run/f'neural-{step:05d}.npz'),method='use_rule'))
            return 'Pruning ordered for next start.'
        else:raise ValueError('Unavailable control on Android.')
        files[mra.MANIFEST]=mra.manifest_bytes(ed,root,overrides=files)
        rj.publish(ed,root,files,allowed=set(files));return 'Change validated and committed with engine journal.'

def cancel_pending(base):
    base=Path(base)
    if busy(base):raise ValueError('Worker is active; cannot cancel pending launch.')
    (base/TICKET).unlink(missing_ok=True)
