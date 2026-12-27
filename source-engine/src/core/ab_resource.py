import fcntl, os, signal, threading
from pathlib import Path

EFF = "/proc/1/root/dev/cpuset/effective_cpus"
CC = "/proc/1/root/sys/devices/system/cpu/cpu4/core_ctl/min_cpus"

WL = "/proc/1/root/sys/power/wake_lock"
WU = "/proc/1/root/sys/power/wake_unlock"
LOCK_NAME = "pit-zeddybase-ab"   # Batch 04 (S7): Zeddybase's own wake lock; unlocking it never drops another line's
LEGACY_LOCK_NAMES = ("pit-zeddy-ab",)   # the wake lock every earlier line (zz, zeddy111 seeds) takes while it trains
TRAINER_SCRIPTS = ("r12_launch.py",)    # the launcher file name every line of this engine family uses
ROOTFS = "/data/local/pit/rootfs"


def foreign_trainers(own_script, proc="/proc", wake_lock=None):
    """Batch 04 (S7): reasons another line's trainer holds this phone's shared CPU controls, or []. Read-only: it signals
    nothing and changes nothing. A wake lock held under the earlier lines' name counts; so does any python process
    running a launcher whose real path is not this repo's (a relative launcher whose folder cannot be read counts too:
    unknown is treated as busy). Cooperative: it cannot stop another line from starting later."""
    out = []
    wl = WL if wake_lock is None else wake_lock
    try:
        held = set(Path(wl).read_text().split())
    except Exception:
        held = set()
    out += [f"wake lock {n} is held (an earlier line is training)" for n in LEGACY_LOCK_NAMES if n in held]
    want = os.path.realpath(own_script)
    try:
        entries = [p for p in Path(proc).iterdir() if p.name.isdigit()]
    except OSError:
        entries = []
    for d in entries:
        if int(d.name) == os.getpid():
            continue
        try:
            argv = [x.decode(errors="replace") for x in (d / "cmdline").read_bytes().split(b"\0") if x]
        except OSError:
            continue
        if not argv or not os.path.basename(argv[0]).startswith("python"):
            continue
        script = next((a for a in argv[1:] if os.path.basename(a) in TRAINER_SCRIPTS), None)
        if script is None:
            continue
        if script.startswith("/"):
            full = script[len(ROOTFS):] if script.startswith(ROOTFS) else script
        else:
            try:
                cwd = os.readlink(d / "cwd")
            except OSError:
                out.append(f"pid {d.name} runs {script} from a folder that cannot be read"); continue
            cwd = (cwd[len(ROOTFS):] or "/") if cwd.startswith(ROOTFS) else cwd
            full = os.path.join(cwd, script)
        if os.path.realpath(full) != want:
            out.append(f"pid {d.name} runs another trainer: {os.path.realpath(full)}")
    return out

def proc_cpu():
    try:
        data = Path("/proc/self/stat").read_text()
        return int(data[data.rfind(")") + 2:].split()[36])
    except Exception:
        return -1

def avail_cpus():
    try:
        out = set()
        for part in Path(EFF).read_text().strip().split(","):
            lo, _, hi = part.partition("-")
            out |= set(range(int(lo), int(hi or lo) + 1))
        return out or set(range(8))
    except Exception:
        return set(range(8))

class ABResourceGuard:
    def __init__(self, track, target_core, lock_dir, own_script=None):
        self.track = track
        self._acquired = False   # Batch 04: release() touches shared state only if acquire() completed
        self.own_script = Path(own_script) if own_script else Path(lock_dir).resolve().parents[1] / "z111/engine/r12_launch.py"
        self.target_core = int(target_core)
        self.lock_dir = Path(lock_dir)
        self.lock_dir.mkdir(parents=True, exist_ok=True)
        self.pid_file = self.lock_dir / f".track_{track}.pid"
        self.state_lock = self.lock_dir / ".res_coord.lock"
        self.cc_orig_file = self.lock_dir / ".cc_orig"
        self.stop_req = False
        self._stop_evt = threading.Event()
        self._thread = None
        self.affinity_ok = False
        self.last_error = ""
        self.actual_core = -1
        self.allowed = []

    def _with_lock(self, fn):
        with open(self.state_lock, "w") as lf:
            fcntl.flock(lf, fcntl.LOCK_EX)
            try:
                return fn()
            finally:
                fcntl.flock(lf, fcntl.LOCK_UN)

    def _active_peers(self):
        active = 0
        for p in self.lock_dir.glob(".track_*.pid"):
            try:
                pid = int(p.read_text().strip())
                os.kill(pid, 0)
                active += 1
            except Exception:
                p.unlink(missing_ok=True)
        return active

    def acquire(self):
        busy = foreign_trainers(self.own_script)   # Batch 04 (S7): before anything shared is touched
        if busy:
            self.last_error = "; ".join(busy)
            raise RuntimeError("shared hardware busy, Zeddybase does not start while another line trains (nothing was "
                               "signalled or changed): " + self.last_error)
        signal.signal(signal.SIGTERM, lambda *_: setattr(self, "stop_req", True))
        def _up():
            self.pid_file.write_text(str(os.getpid()))
            try:
                if Path(WL).exists(): Path(WL).write_text(LOCK_NAME)
            except Exception as exc:
                self.last_error = f"wake_lock:{exc}"
            try:
                if not self.cc_orig_file.exists() and Path(CC).exists():
                    self.cc_orig_file.write_text(Path(CC).read_text().strip())
                if Path(CC).exists():
                    Path(CC).write_text("4")
            except Exception:
                pass
        self._with_lock(_up)
        self._acquired = True
        self.enforce_affinity()
        self._thread = threading.Thread(target=self._watchdog, daemon=True)
        self._thread.start()

    def enforce_affinity(self):
        want = {self.target_core}
        errs = []
        for tid_s in os.listdir("/proc/self/task"):
            tid = int(tid_s)
            try:
                os.sched_setaffinity(tid, want)
                if os.sched_getaffinity(tid) != want:
                    errs.append(f"tid={tid}: affinity mismatch")
            except OSError as exc:
                errs.append(f"tid={tid}:{exc}")
            try:
                os.setpriority(os.PRIO_PROCESS, tid, -5)
            except OSError:
                pass
        self.allowed = sorted(os.sched_getaffinity(os.getpid()))
        self.actual_core = proc_cpu()
        self.affinity_ok = self.allowed == [self.target_core] and not errs
        self.last_error = "; ".join(errs)
        return self.actual_core, self.allowed, self.affinity_ok

    def _watchdog(self):
        while not self._stop_evt.wait(10.0):
            self.enforce_affinity()

    def release(self):
        self._stop_evt.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        if not self._acquired:   # Batch 04: a refused or failed acquire changed nothing, so release changes nothing
            return
        self._acquired = False
        def _down():
            self.pid_file.unlink(missing_ok=True)
            # Batch 04 (S7): core control is phone-wide; never restore it while another line's trainer is running
            if self._active_peers() == 0 and self.cc_orig_file.exists() and not foreign_trainers(self.own_script):
                try:
                    orig_v = self.cc_orig_file.read_text().strip()
                    if orig_v and Path(CC).exists():
                        Path(CC).write_text(orig_v)
                except Exception:
                    pass
                self.cc_orig_file.unlink(missing_ok=True)
            if self._active_peers() == 0:
                try:
                    if Path(WU).exists(): Path(WU).write_text(LOCK_NAME)
                except Exception:
                    pass
        self._with_lock(_down)
