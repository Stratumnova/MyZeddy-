"""Foreground Android worker. No shell, no subprocess, no research-root access."""
from pathlib import Path
import fcntl, os, sys, json, runpy, contextlib
import mobile_control as mc
class AndroidGuard:
    def __init__(self,base,nonce,power=None,probe=None,run=None,engine=None):
        import mobile_hardware as hw
        self.hw=hw;self.base=Path(base);self.nonce=nonce;self.probe=probe;self.run=run;self.engine=engine
        self.stop_req=False;self.reason='';self.started=False;self.original=os.sched_getaffinity(0)
        self.settings=hw.config(base);self.selected=set(sorted(self.original)[-self.settings['cpu_cores']:])
        self.core=max(self.selected) if self.selected and self.settings['cpu_enabled'] else None;self.affinity_ok=False;self.changed=False
    def owner_stop(self,waiting=False):
        f=self.base/'android-immediate-stop.json'
        if f.is_file() and mc.load(f).get('nonce')==self.nonce:return True
        if waiting and self.run is not None:
            import run_control as rc
            if rc.read_stop(self.run):return True
        return False
    def refuse(self,reason,sample):
        self.stop_req=True;self.reason=reason;self.hw.event(self.base,'stopped',reason,sample)
        return self.core,sorted(os.sched_getaffinity(0)),False
    def enforce_affinity(self):
        import time
        hw=self.hw;sample=hw.measure(self.probe)
        if self.owner_stop():return self.refuse('Owner requested immediate stop.',sample)
        if self.settings['cpu_enabled']:
            try:
                if len(self.selected)!=self.settings['cpu_cores']:raise OSError('Requested CPU count exceeds eligible CPU count')
                os.sched_setaffinity(0,self.selected);self.changed=True
                if os.sched_getaffinity(0)!=self.selected:raise OSError('CPU allocation not applied')
            except OSError:return self.refuse('Selected CPU allocation unavailable; adjust hardware settings.',sample)
        self.affinity_ok=bool(os.sched_getaffinity(0))
        if not self.affinity_ok:return self.refuse('No eligible logical CPU.',sample)
        problem=hw.check(self.settings,sample)
        if problem:
            # No startup wait and no automatic launch. Resume is limited to an already running, explicitly authorized worker.
            if not self.started or not self.settings['auto_resume'] or problem[0]!='limit':
                return self.refuse(problem[1],sample)
            deadline=time.monotonic()+self.settings['max_wait_minutes']*60;good_since=None
            hw.event(self.base,'cooldown',problem[1],sample)
            while time.monotonic()<deadline:
                if self.owner_stop(True):return self.refuse('Owner stopped during cooldown; resume manually.',sample)
                try:self.engine.gate('launch')
                except Exception:return self.refuse('Owner authorization expired during cooldown.',sample)
                time.sleep(2);sample=hw.measure(self.probe);problem=hw.check(self.settings,sample)
                if problem:
                    good_since=None
                    if problem[0]!='limit':return self.refuse(problem[1],sample)
                    hw.event(self.base,'cooldown',problem[1],sample)
                else:
                    if good_since is None:good_since=time.monotonic()
                    if time.monotonic()-good_since>=self.settings['cooldown_seconds']:break
            else:return self.refuse('Cooldown wait expired; resume manually.',sample)
            if self.owner_stop(True):return self.refuse('Owner stopped during cooldown; resume manually.',sample)
        self.started=True
        hw.event(self.base,'ready','Enabled hardware limits satisfied.' if any(self.settings[k] for k,*_ in hw.SENSORS) or self.settings['cpu_enabled'] else 'Android-managed resources; custom guards off.',sample)
        return self.core,sorted(os.sched_getaffinity(0)),True
    def release(self):
        if self.changed:os.sched_setaffinity(0,self.original)

def run_one(base,power=None,probe=None):
    base=Path(base).resolve()
    if not mc.FINAL_LAUNCH_APPROVED:raise PermissionError('Android launch authorization closed.')
    from portable_bridge import init
    root=init(base);ed=root/'z111/engine';ticket=base/mc.TICKET
    import run_control as rc,release_journal as rj
    with (base/'android-worker.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        t=mc.load(ticket);nonce=t['nonce']
        normal=False
        try:
            engine=mc.build_engine(root,base/'companion');engine.gate('launch')
            if t.get('sequence_id'):
                import mobile_sequence as seq
                v=seq.status(base)
                if not v.get('armed') or v.get('sequence_id')!=t['sequence_id']:raise PermissionError('Sequence held before next start.')
            with rj.Lock(ed,shared=True):
                if t['config']!=rc.digest(ed/'r12-run.json') or t['settings']!=rc.digest(ed/'z111-settings.json'):raise ValueError('Launch evidence changed.')
                cfg=engine.cfg();rd=Path(cfg['run_dir'])
                if t['run']!=rd.name or rd!=root/'runs'/cfg['run_id']:raise ValueError('Run identity mismatch.')
                os.environ['ZEDDY_LAUNCH_NONCE']=nonce;os.environ['MYZEDDY_SLEEP_XRAY']=str(rd/'sleep-xray.jsonl')
                os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
                import answer_limits
                policy=answer_limits.configure(base,root)
                import trainer_candidate as tc
                tc.verify_loaded_settings();tc.verify_release_integrity();tc.preflight(rd)
                guard=AndroidGuard(base,nonce,power,probe,rd,engine)
                try:
                    if not guard.enforce_affinity()[2]:raise RuntimeError(guard.reason or 'Android resource guard refused startup.')
                    rd.mkdir(exist_ok=True)
                    with (rd/'.writer.lock').open('a') as w:
                        fcntl.flock(w,fcntl.LOCK_EX|fcntl.LOCK_NB)
                        before={p.name for p in rd.glob('owner-stop-done-*.json')}
                        try:tc._launch(rd,tc.RELEASE,guard=guard)
                        except RuntimeError:
                            if guard.stop_req:raise RuntimeError(guard.reason)
                            raise
                        after={p.name for p in rd.glob('owner-stop-done-*.json')}
                        saves=rc.joint_steps(rd)
                        normal=(before==after and not guard.stop_req and bool(saves) and saves[-1]==cfg['lessons']==cfg['stop_at']
                            and rc.pending_presleep(rd) is None and not rc.read_stop(rd) and not (rd/'owner-pause.json').exists())
                    # Commit/recover all scheduled exam evidence under the release lock.
                    # The engine never counts an uncommitted report as a pass.
                    from mobile_exam import admin
                    ea=admin(root)
                    result=ea.recover(root)
                    if not result['ok'] or ea.evidence_problem(root):raise RuntimeError('Exam evidence is not verified; sequence held.')
                finally:guard.release()
            if normal and policy['settings']['mode']=='manual':
                import mobile_backup as mb
                mb.write(base/'answer-limits.json',mb.canonical(dict(policy['settings'],mode='auto')))
            rc.write_atomic(base/'android-last-result.json',dict(answer_policy=policy,nonce=nonce,status='finished',normal_set_end=normal,time=mc.now()))
        except BaseException as e:
            rc.write_atomic(base/'android-last-result.json',dict(nonce=nonce,status='refused_or_stopped',reason=str(e)[:300],time=mc.now()))
            raise
        finally:
            if ticket.is_file() and mc.load(ticket).get('nonce')==nonce:ticket.unlink()
            (base/'android-immediate-stop.json').unlink(missing_ok=True)

    return normal
def run(base,power=None,probe=None):
    import mobile_sequence as seq
    base=Path(base).resolve()
    for _ in range(4):
        try:normal=run_one(base,power,probe)
        except BaseException:
            if seq.status(base).get('armed'):seq.hold(base,'Foreground run interrupted.')
            raise
        if not seq.advance(base,normal):return
        # Worker process only: discard per-release module snapshots before next set.
        root=(base/'workspace').resolve()
        for name,mod in list(sys.modules.items()):
            file=getattr(mod,'__file__',None)
            if file and Path(file).resolve().is_relative_to(root):sys.modules.pop(name,None)
        if hasattr(mc,'BASE_ENGINE'):del mc.BASE_ENGINE
    seq.hold(base,'Four-set sequence ceiling reached.')
    if not mc.busy(base):mc.cancel_pending(base)

def publication_selfcheck(base):
    """Real checkpoint publication in a throwaway private directory, zero learning."""
    import tempfile
    import trainer_candidate as tc
    import approval_journal_candidate as aj
    import governance_checkpoint as gc
    from joint_commit import recover
    with tempfile.TemporaryDirectory(prefix='publication-qa-',dir=base) as work:
        root=Path(work);t=tc.Trainer();parent=t.save(root)
        _,_,meta,_,_,_,tip=recover(root,tc.Trainer.load_neural)
        assert meta['step']==0 and tip==parent and not t.model.params
        original=(root/'joint-00000.json').read_bytes()
        pending=root/'pending';pending.write_bytes(b'conflict')
        try:gc.publish_noreplace(pending,root/'joint-00000.json')
        except FileExistsError:pass
        else:raise AssertionError('Immutable marker overwritten')
        assert pending.read_bytes()==b'conflict' and (root/'joint-00000.json').read_bytes()==original
        row=dict(group=1,approval=1,amount=50)
        assert aj.record(root,row)==aj.record(root,row)
        try:aj.record(root,dict(row,amount=200))
        except ValueError:pass
        else:raise AssertionError('Conflicting approval accepted')
        t.meta.update(step=99,data_hash='synthetic-publication-fixture')
        marker_hash=t.save_presleep(root,parent,0.)
        import run_control as rc
        names=rc.presleep_names(100)
        assert all((root/n).is_file() for n in names) and gc.digest(root/names[2])==marker_hash
        assert t.opt.step==0 and not t.model.params
    return dict(governance=True,joint=True,approval=True,presleep=True,no_overwrite=True,training_started=False)

def service_selfcheck(base,nonce,power=None,probe=None):
    """Actual foreground process, same private runtime and worker lock, no learning code."""
    import re
    from portable_bridge import init
    base=Path(base).resolve()
    if not isinstance(nonce,str) or not re.fullmatch('[0-9a-f-]{36}',nonce):raise ValueError('Diagnostic identity invalid.')
    with (base/'android-worker.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (base/mc.TICKET).exists():raise PermissionError('Pending launch; diagnostic refused.')
        root=init(base)
        import run_control as rc,release_journal as rj,numpy as np
        from mobile_exam import admin
        with rj.Lock(root/'z111/engine',shared=True):
            cfg=mc.load(root/'z111/engine/r12-run.json');run=Path(cfg['run_dir'])
            import make_release_audit as mra
            if (root/mra.MANIFEST).read_bytes()!=mra.manifest_bytes(root/'z111/engine',root):raise ValueError('Engine manifest mismatch.')
            publication=publication_selfcheck(base)
            guard=AndroidGuard(base,nonce,power,probe)
            try:core,affinity,ok=guard.enforce_affinity()
            finally:guard.release()
            rc.write_atomic(base/'android-service-check.json',dict(nonce=nonce,ok=bool(ok),pid=os.getpid(),numpy=np.__version__,core=core,affinity=affinity,save=rc.joint_steps(run)[-1:] or [],publication=publication,training_started=False,time=mc.now()))
