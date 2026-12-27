"""Run control files (Zeddybase Batch 03, approved by Zed 2026-12-26). Standard library only: read by the trainer, written by
owner.py. Every file lives in the run's own folder (RUN run_dir), so no other run (S28 included) can ever be affected.

stop_at (D01)
  r12-run.json stop_at is enforced: the trainer stops after committing the save at stop_at. It must be a whole number (not a
  bool), a multiple of 25, 0 < stop_at <= lessons. The unreleased template (lessons 0, stop_at 0) cannot start. stop_at equal
  to the committed tip is a no-op start (nothing trained); below the tip is refused (never an implicit roll-back).

Stop request (D02/D04): owner-stop.json
  Written atomically by `owner.py stop` only while this run's trainer is confirmed running; it names the run, the trainer PID
  and that PID's start time, and a request id. The trainer looks for it at every committed boundary: before the first lesson
  of a start, right after each committed 25-lesson save (so also right after a Sleep's save). When it matches this run and
  this trainer process it is consumed exactly once (renamed to owner-stop-done-NNNNN-<request>.json) and the trainer exits
  cleanly at that committed save: no lesson is lost. A request that names another run or another process is not consumed:
  the trainer stops (the safe direction) and the next start is refused until `owner.py stop --clear` archives it. A request
  found at start that was written for an earlier process (stale) also refuses the start until cleared. A request arriving
  during a Sleep takes effect at that Sleep's save; one arriving after the final save is consumed at exit. `owner.py stop
  --now` keeps the old immediate stop (SIGTERM): it ends before the next lesson and the lessons since the last save are run
  again on restart (a crash or kill always means that replay).

Pre-Sleep pause (D03): owner-presleep.json (owner setting, off unless present)
  When on, at every 100th lesson the trainer trains the awake part of that lesson, then writes a separate snapshot and exits:
    presleep-NNNNN.npz            model, optimizer (moments, clocks), RNG, all metadata, presented and recent lessons
    presleep-governance-NNNNN.json reward state, tags, history (bound to the npz by digest)
    presleep-NNNNN.json            the marker, written last: step, phase, digests, parent = digest of the last joint,
                                   run id, curriculum and settings digests, seed, share mode
  It is not a joint: the joint chain, resume and the exam watcher ignore it. The Sleep runs only after `owner.py sleep`
  writes owner-sleep-approval.json bound to that marker (digest, step, run, parent). On the next start the trainer checks
  the marker against the snapshot and the chain, loads it and runs the Sleep, the maintenance and the save of that lesson,
  then archives the snapshot (presleep-done-*) and the approval. Crash windows: before the marker exists the run resumes
  from its last joint and the lessons replay (deterministic); after the marker (with or without the approval, or during
  the Sleep) the run resumes from the snapshot again, so the awake lesson is never trained twice and only one Sleep is
  ever committed; after the joint is committed a leftover snapshot is archived, not run.
"""
import json, os, tempfile, hashlib, time
from pathlib import Path

STOP = 'owner-stop.json'; PRESLEEP = 'owner-presleep.json'; APPROVAL = 'owner-sleep-approval.json'
STARTED = 'trainer-started.json'   # Batch 04: written by the trainer once every start check has passed (pid, pid start, save)
OWNER_FILES = (PRESLEEP,)   # owner settings that may exist in a run folder before its first save


class ControlError(Exception): pass


def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_atomic(path, obj):
    path = Path(path); fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.ctl-')
    try:
        with os.fdopen(fd, 'w') as f: f.write(json.dumps(obj, indent=1) + '\n'); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp): os.unlink(tmp)
        raise
    d = os.open(path.parent, os.O_RDONLY)
    try: os.fsync(d)
    finally: os.close(d)


def archive(path, new_name):
    """Rename once (never overwrite an earlier archive)."""
    path = Path(path); dst = path.parent / new_name; n = 1
    while dst.exists(): dst = path.parent / f'{new_name}.{n}'; n += 1
    os.rename(path, dst); return dst


def stop_at_problem(run):
    s, n = run.get('stop_at'), run.get('lessons')
    if type(s) is not int or type(n) is not int: return 'stop_at and lessons must be whole numbers'
    if n == 0 and s == 0: return 'the run file is the unreleased template (lessons 0, stop_at 0): nothing can start'
    if s % 25 or not 0 < s <= n: return f'stop_at must be a multiple of 25 with 0 < stop_at <= lessons ({n}); it is {s}'
    return None


def joint_steps(root):
    root = Path(root)
    return sorted(int(p.stem.split('-')[1]) for p in root.glob('joint-[0-9]*.json')) if root.is_dir() else []


# --- stop request -----------------------------------------------------------------------------------------------------
def read_stop(root):
    f = Path(root) / STOP
    if not f.exists(): return None
    try: x = json.loads(f.read_text())
    except (OSError, ValueError): return dict(invalid=True)
    return x if isinstance(x, dict) else dict(invalid=True)


def stop_for_me(x, run_id, pid, started):
    return (not x.get('invalid') and x.get('run_id') == run_id and x.get('pid') == pid and started is not None
            and x.get('pid_start') == started and isinstance(x.get('request_id'), str))


def consume_stop(root, step, x):
    rid = ''.join(c for c in x['request_id'] if c.isalnum() or c == '-')[:40]
    return archive(Path(root) / STOP, f'owner-stop-done-{step:05d}-{rid}.json')


def read_started(root):
    f = Path(root) / STARTED
    try: x = json.loads(f.read_text())
    except (OSError, ValueError): return None
    return x if isinstance(x, dict) else None


def started_matches(x, run_id, confirmed):
    """Batch 04 (C3): the started marker belongs to a confirmed running trainer: same run, same PID AND the same PID start
    time (confirmed = {pid: start time} from proc_match.scan). A reused PID has another start time and never matches."""
    if not isinstance(x, dict) or x.get('run_id') != run_id: return False
    pid = x.get('pid'); started = confirmed.get(pid) if isinstance(pid, int) else None
    return started is not None and x.get('pid_start') == started


def started_for_launch(x, run_id, pid, nonce):
    """Batch 04 (C3): the marker was written by THIS launch (owner.py start's per-launch nonce), also after a fast exit."""
    return (isinstance(x, dict) and isinstance(nonce, str) and len(nonce) >= 16 and x.get('run_id') == run_id
            and x.get('pid') == pid and x.get('launch_nonce') == nonce)


def rollback_problem(run_dir):
    """A reason to refuse a start or a release while a rollback of this run is unfinished (rollback.py), or None."""
    rd = Path(run_dir); arch = rd.parent / (rd.name + '-rollbacks')
    if arch.is_symlink(): return 'the rollback archive folder is a symlink: ask Zed'
    for d in sorted(arch.iterdir()) if arch.is_dir() else []:   # 2026-12-27: a folder without a journal = interrupted preparation
        if not d.is_dir() or d.is_symlink(): continue
        j = d / 'JOURNAL.json'
        if not j.exists(): return f'an unfinished rollback ({d.name}, preparing): rollback.py recover first'
        try:
            x = json.loads(j.read_text()); s = x.get('state') if isinstance(x, dict) else 'unreadable'
        except (OSError, ValueError): s = 'unreadable'
        if s not in ('committed', 'undone', 'abandoned'): return f'an unfinished rollback ({d.name}, {s}): rollback.py recover first'
    return None


def waiting_problem(root):
    """Batch 04 (B3-R2): a reason to refuse anything that would change the plan or settings a waiting pre-Sleep snapshot is
    bound to, or None. Unreadable marker state refuses too."""
    try: p = pending_presleep(root)
    except ControlError as e: return str(e)
    if p is None: return None
    return (f'a pre-Sleep pause is waiting at lesson {p[0]}: its snapshot is bound to the current plan and settings, so releases, '
            f'continuations and setting changes are refused until owner.py sleep approves it and the Sleep is committed')


# --- pre-Sleep pause --------------------------------------------------------------------------------------------------
def presleep_on(root): return (Path(root) / PRESLEEP).is_file()


def presleep_names(step):
    return f'presleep-{step:05d}.npz', f'presleep-governance-{step:05d}.json', f'presleep-{step:05d}.json'


def presleep_markers(root):
    root = Path(root)
    return sorted((int(p.stem.split('-')[1]), p) for p in root.glob('presleep-[0-9]*.json')) if root.is_dir() else []


def pending_presleep(root):
    """The one marker past the committed tip, or None. Raises if there is more than one."""
    tip = (joint_steps(root) or [-1])[-1]
    pend = [(s, p) for s, p in presleep_markers(root) if s > tip]
    if len(pend) > 1: raise ControlError('more than one pre-Sleep marker past the last save: ' + ', '.join(p.name for _, p in pend))
    return pend[0] if pend else None


def approval_problem(root, marker, run_id):
    f = Path(root) / APPROVAL
    if not f.exists(): return 'no Sleep approval (owner.py sleep)'
    try: a = json.loads(f.read_text())
    except (OSError, ValueError): return 'the Sleep approval file is not valid JSON'
    m = json.loads(Path(marker).read_bytes())
    want = dict(operator='Zed', action='run_sleep', run_id=run_id, step=m['step'], marker=Path(marker).name,
                marker_sha256=digest(marker), parent=m['parent'])
    bad = [k for k, v in want.items() if a.get(k) != v]
    return ('the Sleep approval does not match the pending pre-Sleep marker (' + ', '.join(bad) + ')') if bad else None


def archive_presleep(root, step):
    root = Path(root); out = []
    for name in presleep_names(step):
        if (root / name).exists(): out.append(archive(root / name, name.replace('presleep-', 'presleep-done-', 1)).name)
    a = root / APPROVAL
    if a.exists():
        try: s = json.loads(a.read_text()).get('step')
        except (OSError, ValueError): s = None
        if s == step: out.append(archive(a, f'owner-sleep-approval-done-{step:05d}.json').name)
    return out
