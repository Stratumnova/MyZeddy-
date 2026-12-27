"""Foreground Android worker. No shell, no subprocess, no research-root access."""
from pathlib import Path
import fcntl, os, sys, json, runpy, contextlib
import mobile_control as mc
class AndroidGuard:
    def __init__(self,base,nonce,power):
        self.base=Path(base);self.nonce=nonce;self.power=power;self.stop_req=False
        self.original=os.sched_getaffinity(0)
        allowed=(self.original & {4,5,6,7}) or self.original
        if not allowed:raise RuntimeError('No eligible Android CPU available; launch refused.')
        self.core=max(allowed);self.affinity_ok=False
    def enforce_affinity(self):
        f=self.base/'android-immediate-stop.json'
        if f.is_file() and mc.load(f).get('nonce')==self.nonce:self.stop_req=True
        if self.power is not None and self.power.getCurrentThermalStatus()>=3:self.stop_req=True
        try:
            os.sched_setaffinity(0,{self.core})
            self.affinity_ok=os.sched_getaffinity(0)=={self.core}
        except OSError:self.affinity_ok=False
        return self.core,sorted(os.sched_getaffinity(0)),self.affinity_ok and not self.stop_req
    def release(self):os.sched_setaffinity(0,self.original)

def run_one(base,power=None):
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
                import trainer_candidate as tc
                tc.verify_loaded_settings();tc.verify_release_integrity();tc.preflight(rd)
                guard=AndroidGuard(base,nonce,power)
                try:
                    if not guard.enforce_affinity()[2]:raise RuntimeError('Android resource guard refused startup.')
                    rd.mkdir(exist_ok=True)
                    with (rd/'.writer.lock').open('a') as w:
                        fcntl.flock(w,fcntl.LOCK_EX|fcntl.LOCK_NB)
                        before={p.name for p in rd.glob('owner-stop-done-*.json')}
                        tc._launch(rd,tc.RELEASE,guard=guard)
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
            rc.write_atomic(base/'android-last-result.json',dict(nonce=nonce,status='finished',normal_set_end=normal,time=mc.now()))
        except BaseException as e:
            rc.write_atomic(base/'android-last-result.json',dict(nonce=nonce,status='refused_or_stopped',reason=str(e)[:300],time=mc.now()))
            raise
        finally:
            if ticket.is_file() and mc.load(ticket).get('nonce')==nonce:ticket.unlink()
            (base/'android-immediate-stop.json').unlink(missing_ok=True)

    return normal
def run(base,power=None):
    import mobile_sequence as seq
    base=Path(base).resolve()
    for _ in range(4):
        try:normal=run_one(base,power)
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

def service_selfcheck(base,nonce,power=None):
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
            guard=AndroidGuard(base,nonce,power)
            try:core,affinity,ok=guard.enforce_affinity()
            finally:guard.release()
            rc.write_atomic(base/'android-service-check.json',dict(nonce=nonce,ok=bool(ok),pid=os.getpid(),numpy=np.__version__,core=core,affinity=affinity,save=rc.joint_steps(run)[-1:] or [],training_started=False,time=mc.now()))
