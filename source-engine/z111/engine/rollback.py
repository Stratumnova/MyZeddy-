"""Explicit, non-destructive rollback of THIS repo's run to an earlier committed save (Zeddybase, 2026-12-26, owner request;
hardened 2026-12-27 after GPT's independent audit of 025858c).
Nothing is ever deleted. Everything after the chosen save is moved into an archive beside the run folder, and the move is
recorded as a durable transaction that can be undone. This tool never trains, never launches and never signals any process.

  python3 -I z111/engine/rollback.py list                 the committed saves, which are candidates, the current tip
  python3 -I z111/engine/rollback.py plan STEP            dry run (read-only): exactly what would be archived, and the
                                                          plan digest that an apply must quote
  python3 -I z111/engine/rollback.py apply STEP --approval DIGEST
                                                          do it, only if the run is stopped and the plan is unchanged
  python3 -I z111/engine/rollback.py status               unfinished rollback (if any) and the rollback history
  python3 -I z111/engine/rollback.py recover              undo an interrupted rollback (prepared, not committed)
Every answer is one JSON object on stdout. Exit 0: done or shown; 2: refused, nothing changed ("refused" says why);
3: an unfinished rollback must be recovered first.

What a rollback to save S moves into <run_dir>-rollbacks/<id>/<area>/<path> (area run, exam or records; same file system:
plain renames, hashes kept):
  - the joint, neural and governance files of every save after S (and any orphan of a later step);
  - the later branch's records: exam results and their publication markers (<run>-exam/exam-g1-NNNNN.*, admin-NNNNN.json,
    private/, broken/NNNNN-K/), tracker/x-ray files under records/ with a step after S, step-named done-files;
  - the later branch's owner decisions: growth approvals (approval-G-N.json) not yet committed at S, and a prune or surgery
    order applied after S. A decision is never replayed into another branch: Zed decides again.
Kept: saves 0..S untouched (so the chain, its identity and every digest stay as they were), logs, settings, the plan, owner
settings. Refused (nothing changes): a trainer or exam watcher running or ambiguous, the run's writer lock or the release lock
held (a trainer or an exam administration holds it), a release journal or an unfinished rollback, any pre-Sleep snapshot or
marker, a waiting stop request, Sleep approval, growth pause or decision, an unapplied prune/surgery order, any file it does
not know, any symlink or non-regular file where a file is moved, a broken chain, a save not bound to the current plan, seed
or share mode, a different file system.

Transaction (2026-12-27): the archive id is rb-<tip>-to-<target>-<tip joint sha 12>-<NN>, NN the next free number (earlier
archives, undone ones included, are kept; an identical second rollback gets the next number; the id is part of the approved
plan). The journal holds ONLY archive-relative paths (area + path), the plan, its digest, and the exact history bytes before
and after. The prepared journal is durable (fsync) before the first move. recover takes the same locks as apply, validates the
whole journal (digest, run id, archive id, allowed paths, no duplicates, no escaping components, history bytes and digests)
and checks EVERY move (exactly one side present, regular file, digest equal) BEFORE it restores anything; then it restores,
re-checks every digest, restores the history byte for byte, verifies the restored chain and only then marks the journal
undone. An archive folder without a journal (a crash while preparing, before any move) is marked abandoned by recover when it
holds nothing but a temporary journal; otherwise it is left for Zed. Nothing is ever deleted except the history file this tool
itself created, on undo.
Seed: a rollback is a recorded branch decision, not a new seed. Continuing after it with new lessons (continue_pack.py)
keeps the seed; rolling back to save 0 and changing the established materials is a restart from zero (rule 5a: next seed,
Zed's decision; continue_pack.py refuses it on the same seed). Old exam results are archived, never counted for the new branch."""
import hashlib, json, os, re, stat, sys, time
from pathlib import Path, PurePosixPath
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path.insert(0, str(E))
import run_control as rc, release_journal as rj, proc_match as pm

TRAINER = 'z111/engine/r12_launch.py'; WATCH = 'z111/exam/exam_watch.sh'
STEP_FILE = re.compile(r'^(joint|neural|governance)-(\d{5})\.(json|npz)$')
DONE_FILE = re.compile(r'^(presleep-done|owner-stop-done|owner-sleep-approval-done)-(\d{5})\b')
APPROVAL_FILE = re.compile(r'^approval-\d+-\d+\.json$')
ORDER_FILES = ('owner-boundary-prune.json', 'owner-boundary-surgery.json')
RECORD_FILE = re.compile(r'-(\d{5})\.[A-Za-z0-9.]+$')
EXAM_FILE = re.compile(r'^exam-g1-(\d{5})\.(json|md)$')
EXAM_ADMIN = re.compile(r'^admin-(\d{5})\.json$')
EXAM_PRIVATE = re.compile(r'^exam-g1-(\d{5})\.private\.json$')
EXAM_BROKEN = re.compile(r'^(\d{5})-\d{1,3}$')
SAFE_NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$')
ARCH_ID = re.compile(r'^rb-(\d{5})-to-(\d{5})-([0-9a-f]{12})-(\d{2})$')
HEX = re.compile(r'^[0-9a-f]{64}$')
KEEP = {'sleep-xray.jsonl', 'context-retention.md', rc.STARTED, rc.PRESLEEP, 'rollback-history.json'}
KEEP_PREFIX = ('owner-stop-cleared-',)
BLOCK = {rc.STOP: 'a stop request is waiting', rc.APPROVAL: 'a Sleep approval is waiting', 'owner-pause.json': 'a growth pause is waiting',
         'owner-decision.json': 'a growth decision is waiting', 'growth-approval.json': 'a growth approval file is waiting',
         'growth-warning.json': 'a growth warning is waiting', 'invalid-growth-approval.json': 'an invalid growth approval is waiting',
         'pruning-assessment.json': 'a pruning assessment is waiting'}
HISTORY = 'rollback-history.json'
FINAL = ('committed', 'undone', 'abandoned')
AREAS = ('run', 'exam', 'records')


class Refused(Exception): pass
class Unfinished(Exception): pass


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def sha_b(b): return hashlib.sha256(b).hexdigest()
def canon(x): return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
def now(): return time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
def history_bytes(rows): return (json.dumps(rows, indent=1) + '\n').encode()


def load():
    run = json.loads((E / 'r12-run.json').read_text()); st = json.loads((E / 'z111-settings.json').read_text())
    rd = Path(run['run_dir']); return run, st, rd, rd.parent / (rd.name + '-exam'), rd.parent / (rd.name + '-rollbacks')


def area_roots(rd, exam): return dict(run=rd, exam=exam, records=REPO / 'records')


def no_link(p, what):
    """Refuse a symlink (never followed) at p."""
    if Path(p).is_symlink(): raise Refused(f'{what} is a symlink; a rollback never follows links (nothing was changed)')


def kind(p):
    """None (absent), 'file' (regular file), else refuse. Never follows a link."""
    try: s = os.lstat(p)
    except FileNotFoundError: return None
    if stat.S_ISREG(s.st_mode): return 'file'
    raise Refused(f'{Path(p).name}: not a regular file (link, folder or device); left untouched')


def journals(arch):
    out = []
    for j in sorted(arch.glob('*/JOURNAL.json')) if arch.is_dir() else []:
        try: x = json.loads(j.read_text())
        except (OSError, ValueError): x = dict(state='unreadable')
        if not isinstance(x, dict): x = dict(state='unreadable')
        out.append((j, x))
    return out


def preparing(arch):
    """Archive folders with no journal: a crash while preparing (before any move), or something put there by hand."""
    return [d for d in sorted(arch.iterdir()) if d.is_dir() and not d.is_symlink() and not (d / 'JOURNAL.json').exists()] if arch.is_dir() else []


def unfinished(arch):
    return [(j, x) for j, x in journals(arch) if x.get('state') not in FINAL] + [(d / 'JOURNAL.json', dict(state='preparing')) for d in preparing(arch)]


def chain(rd):
    """The committed chain, checked like joint_commit.recover (parents, steps, run id, file digests), without loading a model."""
    out = []; parent = None; step = -1
    for f in sorted(rd.glob('joint-[0-9]*.json')):
        if f.is_symlink(): raise Refused(f'{f.name} is a symlink: the chain is not trusted')
        try: x = json.loads(f.read_bytes())
        except ValueError: raise Refused(f'{f.name} is not readable JSON: the chain is broken')
        want = 0 if step == -1 else step + 25
        if not isinstance(x, dict) or x.get('step') != want or x.get('run_id') != rd.name or x.get('parent') != parent or f.name != f'joint-{want:05d}.json':
            raise Refused(f'{f.name}: the save chain is broken (step, run id or parent); a rollback never re-seals a damaged chain')
        for name, h in ((x.get('checkpoint'), x.get('neural_sha')), (x.get('governance'), x.get('governance_sha'))):
            if not isinstance(name, str) or Path(name).name != name or (rd / name).is_symlink() or not (rd / name).is_file() or sha(rd / name) != h:
                raise Refused(f'{f.name}: {name} does not match its digest; a rollback never re-seals a damaged chain')
        parent = sha(f); step = x['step']
        out.append(dict(step=step, joint_sha=parent, neural_sha=x['neural_sha'], governance_sha=x['governance_sha'], sleep=step > 0 and step % 100 == 0))
    if not out: raise Refused('the run has no committed save')
    return out


def save_meta(rd, step):
    import numpy as np
    with np.load(rd / f'neural-{step:05d}.npz', allow_pickle=False) as z: return json.loads(str(z['meta']))


def busy():
    c, a = pm.scan(REPO, TRAINER, 'python'); w, wa = pm.scan(REPO, WATCH, 'bash')
    if c or a: return 'the trainer is (or might be) running: stop it first (owner.py stop)'
    if w or wa: return 'the exam watcher is (or might be) running: let it finish or stop it first'
    return None


def allowed_rel(area, rel):
    """The archive-relative path of a move is one this tool would ever plan (a forged journal never moves other files)."""
    if not isinstance(rel, str) or not rel or '\\' in rel or '\0' in rel: return False
    p = PurePosixPath(rel)
    if p.is_absolute() or str(p) != rel or any(x in ('', '.', '..') or not SAFE_NAME.match(x) for x in p.parts): return False
    n = p.parts
    if area == 'run':
        return len(n) == 1 and bool(STEP_FILE.match(n[0]) or DONE_FILE.match(n[0]) or APPROVAL_FILE.match(n[0]) or n[0] in ORDER_FILES)
    if area == 'exam':
        if len(n) == 1: return bool(EXAM_FILE.match(n[0]) or EXAM_ADMIN.match(n[0]))
        if len(n) == 2 and n[0] == 'private': return bool(EXAM_PRIVATE.match(n[1]))
        return len(n) == 3 and n[0] == 'broken' and bool(EXAM_BROKEN.match(n[1]))
    if area == 'records': return len(n) >= 2 and n[0] != 'audit' and bool(RECORD_FILE.search(n[-1]))
    return False


def next_archive_id(arch, tip, target, tipsha):
    base = f'rb-{tip:05d}-to-{target:05d}-{tipsha[:12]}'; used = set()
    for d in arch.iterdir() if arch.is_dir() else []:
        if d.name == base: used.add(0)   # a 025858c-style id (no number) is kept and counts as used
        m = ARCH_ID.match(d.name)
        if m and d.name.startswith(base + '-'): used.add(int(m.group(4)))
    n = max(used, default=0) + 1
    if n > 99: raise Refused(f'{base}: 99 archives of this exact rollback already exist; ask Zed')
    return f'{base}-{n:02d}'


def build_plan(target):
    run, st, rd, exam, arch = load()
    if type(target) is not int: raise Refused('STEP must be a whole number')
    if rj.pending(E): raise Refused('an unfinished release journal exists: release_curriculum.py --recover first')
    for p_, w_ in ((rd, 'the run folder'), (exam, 'the exam folder'), (arch, 'the rollback archive folder'), (REPO / 'records', 'the records folder')):
        no_link(p_, w_)
    if unfinished(arch): raise Unfinished('an unfinished rollback exists: rollback.py recover first')
    if not rd.is_dir(): raise Refused('the run has no saves')
    c = chain(rd); steps = [x['step'] for x in c]; tip = steps[-1]
    if target not in steps: raise Refused(f'{target} is not a committed save of this run (saves: {steps[0]}..{tip}, every 25)')
    if target == tip: raise Refused(f'{target} is already the latest save: nothing to roll back')
    tm = save_meta(rd, target); tipm = save_meta(rd, tip)
    if tm.get('step') != target: raise Refused(f'save {target}: its neural file says step {tm.get("step")}')
    if tm.get('seed') != st.get('seed'): raise Refused(f'save {target} has seed {tm.get("seed")}, the settings seed {st.get("seed")}')
    if tm.get('share_mode', st.get('share_mode')) != st.get('share_mode'): raise Refused(f'save {target} was born in share mode {tm.get("share_mode")}')
    dh = tm.get('data_hash')
    if dh != run.get('curriculum_sha256') and not any(p.get('sha256') == dh and target <= p.get('lessons_kept', -1) for p in run.get('lineage', [])):
        raise Refused(f'save {target} is not bound to the released plan or its lineage: the trainer could not resume from it')
    gp = tm.get('growth_policy') or {}; g_t, a_t = gp.get('group', 1), gp.get('approved', 0)
    roots = area_roots(rd, exam); moves = []; keep = 0
    def move(area, f):
        rel = f.relative_to(roots[area]).as_posix()
        if not allowed_rel(area, rel): raise Refused(f'{rel}: a name this tool does not archive; nothing was changed')
        if kind(f) != 'file': raise Refused(f'{rel}: not a regular file')
        moves.append(dict(area=area, rel=rel, sha=sha(f)))
    for f in sorted(rd.iterdir()):
        n = f.name
        if n == '.writer.lock': continue   # a lock file (apply itself opens it): never moved, not part of the plan
        if f.is_dir() or f.is_symlink() or not f.is_file(): raise Refused(f'{n}: a folder, link or special file in the run folder; nothing was changed')
        m = STEP_FILE.match(n)
        if m:
            if int(m.group(2)) > target: move('run', f)
            else: keep += 1
            continue
        if n.startswith('presleep-'):
            if not n.startswith('presleep-done-'): raise Refused(f'{n}: a pre-Sleep snapshot or marker is not a committed save; resolve it first (owner.py sleep and start, or ask Zed)')
        m = DONE_FILE.match(n)
        if m:
            if int(m.group(2)) > target: move('run', f)
            else: keep += 1
            continue
        if n in BLOCK: raise Refused(f'{n}: {BLOCK[n]}; resolve it first')
        if APPROVAL_FILE.match(n):
            try: x = json.loads(f.read_text()); g, a = int(x['group']), int(x['approval'])
            except (ValueError, KeyError, TypeError): raise Refused(f'{n}: an unreadable growth approval; nothing was changed')
            if g > g_t or (g == g_t and a > a_t): move('run', f)
            else: keep += 1
            continue
        if n.startswith('approval-'): raise Refused(f'{n}: a growth approval with an unexpected name; nothing was changed')
        if n in ORDER_FILES:
            try: x = json.loads(f.read_text())
            except ValueError: raise Refused(f'{n}: an unreadable order; nothing was changed')
            key = 'owner_pruning' if 'prune' in n else 'owner_surgery'
            if x in (tm.get(key) or []): keep += 1
            elif x in (tipm.get(key) or []): move('run', f)
            else: raise Refused(f'{n}: an order that has not been applied yet is waiting; resolve it first')
            continue
        if n in KEEP or n.startswith(KEEP_PREFIX): keep += 1; continue
        raise Refused(f'{n}: a file this tool does not know is in the run folder; nothing was changed')
    if exam.is_dir():
        for f in sorted(exam.iterdir()):
            m = EXAM_FILE.match(f.name) or EXAM_ADMIN.match(f.name)
            if m and f.is_symlink(): raise Refused(f'exam/{f.name}: a symlink; nothing was changed')
            if m and int(m.group(1)) > target: move('exam', f)
            elif f.name in ('private', 'broken'):
                no_link(f, f'exam/{f.name}')
                if not f.is_dir(): continue
                for g in sorted(f.iterdir()):
                    if f.name == 'private':
                        m = EXAM_PRIVATE.match(g.name)
                        if m and int(m.group(1)) > target: move('exam', g)
                        elif g.is_symlink(): raise Refused(f'exam/private/{g.name}: a symlink; nothing was changed')
                    else:
                        m = EXAM_BROKEN.match(g.name); no_link(g, f'exam/broken/{g.name}')
                        if m and g.is_dir() and int(m.group(1)) > target:
                            for h in sorted(g.iterdir()):
                                if h.is_dir() or h.is_symlink(): raise Refused(f'exam/broken/{g.name}/{h.name}: a folder or link; nothing was changed')
                                move('exam', h)
    rec = REPO / 'records'
    if rec.is_dir():
        for d in sorted(rec.iterdir()):
            if d.name == 'audit': continue
            if d.is_symlink(): raise Refused(f'records/{d.name}: a symlink; a rollback never follows links (nothing was changed)')
            if not d.is_dir(): continue
            for top, dirs, files in os.walk(d, followlinks=False):
                for x in sorted(dirs):
                    if Path(top, x).is_symlink(): raise Refused(f'{Path(top, x).relative_to(rec)}: a symlink under records; nothing was changed')
                dirs.sort()
                for x in sorted(files):
                    f = Path(top, x); m = RECORD_FILE.search(x)
                    if f.is_symlink() and m: raise Refused(f'{f.relative_to(rec)}: a symlink under records; nothing was changed')
                    if m and int(m.group(1)) > target: move('records', f)
    devs = {os.stat(rd).st_dev, os.stat(rd.parent).st_dev} | ({os.stat(rec).st_dev} if any(m['area'] == 'records' for m in moves) else set()) \
        | ({os.stat(exam).st_dev} if exam.is_dir() else set()) | ({os.stat(arch).st_dev} if arch.is_dir() else set())
    if len(devs) != 1: raise Refused('the run, its exam folder, records and the archive are not on one file system: renames would not be atomic')
    keys = [(m['area'], m['rel']) for m in moves]
    if len(set(keys)) != len(keys): raise Refused('a file would be archived twice; nothing was changed')
    plan = dict(kind='zeddybase-rollback', version=2, run_id=rd.name, target=target, target_joint_sha=c[steps.index(target)]['joint_sha'], tip=tip,
                tip_joint_sha=c[-1]['joint_sha'], lessons_lost_from_active_path=tip - target,
                sleeps_after_target=[s for s in steps if s > target and s % 100 == 0],
                archive_id=next_archive_id(arch, tip, target, c[-1]['joint_sha']), moves=moves, files_kept_in_run=keep,
                curriculum_sha256=run.get('curriculum_sha256'), settings_sha256=sha(E / 'z111-settings.json'), seed=st.get('seed'),
                seed_note=('rolling back to save 0 and then changing the established lessons is a restart from zero: rule 5a gives it the next seed (Zed decides)'
                           if target == 0 else 'same seed: a rollback is a recorded branch decision; new lessons added after it keep the seed'),
                after='nothing is launched; the next owner.py start resumes from save %d (old exam results are archived and never count for the new branch)' % target)
    return plan, sha_b(canon(plan))


def _fsync_dir(d):
    fd = os.open(d, os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)


def write_bytes_durable(path, data):
    """Exact bytes: temporary file, fsync, rename, fsync the folder."""
    path = Path(path); tmp = path.parent / f'.rb-{path.name}.{os.getpid()}.tmp'
    with open(tmp, 'wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path); _fsync_dir(path.parent)


def _writer_lock(rd):
    import fcntl
    no_link(rd / '.writer.lock', 'the run writer lock')
    wl = (rd / '.writer.lock').open('a')
    try: fcntl.flock(wl, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: wl.close(); raise Refused('the run has a writer (its writer lock is held): nothing was changed')
    return wl


def apply(target, approval, operator='Zed', _fault=None):
    def fault(step):
        if _fault == step: raise RuntimeError(f'test fault at {step}')
    with rj.Lock(E):   # exclusive: a running trainer and an exam administration hold it shared, a release holds it exclusive
        why = busy()
        if why: raise Refused(why)
        run, st, rd, exam, arch = load()
        if not rd.is_dir() or rd.is_symlink(): raise Refused('the run has no saves')
        wl = _writer_lock(rd)
        try:
            plan, digest = build_plan(target)
            if approval != digest: raise Refused('the approval does not match the current plan (the run changed since the plan, or it is for another plan): run plan again')
            roots = area_roots(rd, exam)
            hist = rd / HISTORY
            if kind(hist) == 'file': before = hist.read_bytes()
            else: before = None
            try: rows = json.loads(before) if before is not None else []
            except ValueError: raise Refused(f'{HISTORY} is not readable JSON; nothing was changed')
            if not isinstance(rows, list): raise Refused(f'{HISTORY} is not a list; nothing was changed')
            t0 = now()
            after = history_bytes(rows + [dict(time=t0, operator=operator, target=target, from_tip=plan['tip'], tip_joint_sha=plan['tip_joint_sha'],
                                               target_joint_sha=plan['target_joint_sha'], archive=plan['archive_id'], digest=digest, moved=len(plan['moves']))])
            arch.mkdir(exist_ok=True); _fsync_dir(arch.parent)
            ad = arch / plan['archive_id']; ad.mkdir(); _fsync_dir(arch); fault('mkdir')
            j = dict(kind='zeddybase-rollback-journal', version=2, state='prepared', digest=digest, operator=operator, time=t0,
                     history_existed=before is not None, history_before=before.decode() if before is not None else None,
                     history_before_sha=sha_b(before) if before is not None else None, history_after=after.decode(), history_after_sha=sha_b(after), plan=plan)
            rc.write_atomic(ad / 'JOURNAL.json', j)   # durable (fsync file and folder) before the first move
            for i, m in enumerate(plan['moves']):
                s_, d_ = roots[m['area']] / m['rel'], ad / m['area'] / m['rel']
                if kind(s_) != 'file' or sha(s_) != m['sha']: raise RuntimeError(f'{m["rel"]} changed during the rollback')
                d_.parent.mkdir(parents=True, exist_ok=True); os.rename(s_, d_); _fsync_dir(d_.parent); _fsync_dir(s_.parent)
                if i == 0: fault('moving')
            fault('moved')
            write_bytes_durable(hist, after); fault('history')
            j['state'] = 'committed'; j['committed'] = now(); rc.write_atomic(ad / 'JOURNAL.json', j); fault('committed')
        finally: wl.close()
    return dict(ok=True, rolled_back_to=target, from_tip=plan['tip'], archived=len(plan['moves']), archive=str(ad), archive_id=plan['archive_id'],
                digest=digest, next='nothing was launched; owner.py start resumes from save %d' % target)


def validate_journal(jf, j, rd):
    """Everything recover relies on, checked before it touches anything. Returns the plan."""
    where = jf.parent.name
    def bad(why): raise Refused(f'{where}: {why}; the journal and every file are left untouched for Zed')
    if not isinstance(j, dict) or j.get('kind') != 'zeddybase-rollback-journal' or j.get('version') != 2: bad('not a journal this tool wrote (kind/version)')
    if j.get('state') != 'prepared': bad(f'journal state {j.get("state")!r}')
    plan = j.get('plan'); d = j.get('digest')
    if not isinstance(plan, dict) or not isinstance(d, str) or not HEX.match(d) or sha_b(canon(plan)) != d: bad('the plan does not match its digest')
    if plan.get('kind') != 'zeddybase-rollback' or plan.get('version') != 2: bad('not a plan this tool wrote')
    if plan.get('run_id') != rd.name: bad(f'the journal is for run {plan.get("run_id")!r}, not {rd.name!r}')
    if plan.get('archive_id') != where or not ARCH_ID.match(where): bad('the archive id does not match its folder')
    for k in ('target', 'tip'):
        if type(plan.get(k)) is not int: bad(f'{k} is not a whole number')
    for k in ('target_joint_sha', 'tip_joint_sha'):
        if not isinstance(plan.get(k), str) or not HEX.match(plan[k]): bad(f'{k} is not a digest')
    moves = plan.get('moves')
    if not isinstance(moves, list): bad('moves is not a list')
    seen = set()
    for m in moves:
        if not isinstance(m, dict) or set(m) != {'area', 'rel', 'sha'} or m['area'] not in AREAS or not isinstance(m['sha'], str) or not HEX.match(m['sha']):
            bad('a move entry is malformed')
        if not allowed_rel(m['area'], m['rel']): bad(f'move {m.get("area")}/{m.get("rel")!r} is not a path this tool archives')
        if (m['area'], m['rel']) in seen: bad(f'move {m["area"]}/{m["rel"]} is listed twice')
        seen.add((m['area'], m['rel']))
    he = j.get('history_existed')
    if type(he) is not bool: bad('history_existed is not true/false')
    for k in ('history_before', 'history_after'):
        v = j.get(k)
        if (k == 'history_before' and not he):
            if v is not None or j.get('history_before_sha') is not None: bad('history_before given for a history that did not exist')
            continue
        if not isinstance(v, str) or sha_b(v.encode()) != j.get(k + '_sha'): bad(f'{k} does not match its recorded digest')
    return plan


def recover(_fault=None):
    def fault(step):
        if _fault == step: raise RuntimeError(f'test fault at {step}')
    with rj.Lock(E):
        why = busy()
        if why: raise Refused(why)
        run, st, rd, exam, arch = load(); done = []; abandoned = []
        for p_, w_ in ((rd, 'the run folder'), (exam, 'the exam folder'), (arch, 'the rollback archive folder'), (REPO / 'records', 'the records folder')):
            no_link(p_, w_)
        if not arch.is_dir(): return dict(ok=True, undone=[], abandoned=[])
        if not rd.is_dir(): raise Refused('the run folder is missing; left untouched for Zed')
        wl = _writer_lock(rd)
        try:
            # 1. interrupted preparation: a folder with no journal. Nothing was moved before the journal was durable.
            for d in preparing(arch):
                inside = list(d.iterdir())
                if any(not (x.name.startswith('.ctl-') and x.is_file() and not x.is_symlink()) for x in inside):
                    raise Refused(f'{d.name}: an archive folder with files but no journal; left untouched for Zed')
            # 2. validate every unfinished journal and every move BEFORE any change
            work = []
            for jf, j in journals(arch):
                if j.get('state') in FINAL: continue
                plan = validate_journal(jf, j, rd); roots = area_roots(rd, exam); ad = jf.parent; todo = []
                for m in plan['moves']:
                    s_, d_ = roots[m['area']] / m['rel'], ad / m['area'] / m['rel']
                    for p_ in list(s_.parents)[:len(PurePosixPath(m['rel']).parts) - 1] + list(d_.parents)[:len(PurePosixPath(m['rel']).parts)]:
                        if p_.is_symlink(): raise Refused(f'{ad.name}: {p_} is a symlink; left untouched for Zed')
                    ks, kd = kind(s_), kind(d_)
                    if ks and kd: raise Refused(f'{ad.name}: {m["area"]}/{m["rel"]} exists in both places; left untouched for Zed')
                    if not ks and not kd: raise Refused(f'{ad.name}: {m["area"]}/{m["rel"]} is missing in both places; left untouched for Zed (nothing restored)')
                    have = s_ if ks else d_
                    if sha(have) != m['sha']: raise Refused(f'{ad.name}: {m["area"]}/{m["rel"]} ({"in place" if ks else "in the archive"}) does not match its recorded digest; left untouched for Zed (nothing restored)')
                    if kd: todo.append((d_, s_, m['sha']))
                hist = rd / HISTORY; kh = kind(hist); cur = hist.read_bytes() if kh else None
                before = j['history_before'].encode() if j['history_existed'] else None; after = j['history_after'].encode()
                if cur not in (before, after): raise Refused(f'{ad.name}: the rollback history is neither the recorded before nor after state; left untouched for Zed (nothing restored)')
                work.append((jf, j, plan, todo, hist, cur, before))
            # 3. restore, check, mark undone
            for jf, j, plan, todo, hist, cur, before in work:
                for i, (d_, s_, h) in enumerate(reversed(todo)):
                    s_.parent.mkdir(parents=True, exist_ok=True); os.rename(d_, s_); _fsync_dir(s_.parent); _fsync_dir(d_.parent)
                    if i == 0: fault('restoring')
                roots = area_roots(rd, exam)
                for m in plan['moves']:
                    p_ = roots[m['area']] / m['rel']
                    if kind(p_) != 'file' or sha(p_) != m['sha']: raise Refused(f'{m["rel"]} does not match its digest after restoring; the journal stays prepared')
                if j['history_existed']:
                    if cur != before: write_bytes_durable(hist, before)
                elif cur is not None: hist.unlink(); _fsync_dir(rd)
                fault('restored')
                c = chain(rd)
                if c[-1]['step'] != plan['tip'] or c[-1]['joint_sha'] != plan['tip_joint_sha']:
                    raise Refused(f'{jf.parent.name}: the restored chain does not end at the recorded tip; the journal stays prepared')
                j['state'] = 'undone'; j['undone'] = now(); rc.write_atomic(jf, j); done.append(jf.parent.name)
            for d in preparing(arch):
                rc.write_atomic(d / 'JOURNAL.json', dict(kind='zeddybase-rollback-journal', version=2, state='abandoned', time=now(),
                                                         note='interrupted while preparing: no journal was written, so no file was moved; kept, never deleted'))
                abandoned.append(d.name)
        finally: wl.close()
    return dict(ok=True, undone=done, abandoned=abandoned)


def status():
    run, st, rd, exam, arch = load()
    hist = json.loads((rd / HISTORY).read_text()) if (rd / HISTORY).is_file() else []
    return dict(ok=True, run_id=rd.name, unfinished=[dict(id=j.parent.name, state=x.get('state')) for j, x in unfinished(arch)],
                history=hist, archives=sorted(d.name for d in arch.iterdir() if d.is_dir()) if arch.is_dir() else [])


def listing():
    run, st, rd, exam, arch = load()
    c = chain(rd); tip = c[-1]['step']
    return dict(ok=True, run_id=rd.name, tip=tip, saves=[dict(step=x['step'], joint_sha=x['joint_sha'], sleep_save=x['sleep'], candidate=x['step'] != tip)
                                                           for x in c], unfinished_rollback=bool(unfinished(arch)),
                note='candidate only means "not the tip": plan STEP checks every blocker and is the only answer to whether a rollback is possible')


def main(a):
    try:
        if a == ['list']: r = listing()
        elif a == ['status']: r = status()
        elif a == ['recover']: r = recover()
        elif len(a) == 2 and a[0] == 'plan' and a[1].isdigit():
            plan, digest = build_plan(int(a[1])); r = dict(ok=True, digest=digest, plan=plan)
        elif len(a) == 4 and a[0] == 'apply' and a[1].isdigit() and a[2] == '--approval' and re.fullmatch(r'[0-9a-f]{64}', a[3]):
            r = apply(int(a[1]), a[3])
        else: raise Refused(__doc__.split('\n\n')[0] + '\nusage: list | plan STEP | apply STEP --approval DIGEST | status | recover')
    except Unfinished as e: print(json.dumps(dict(ok=False, refused=str(e), recover_first=True))); return 3
    except (Refused, rj.ReleaseError) as e: print(json.dumps(dict(ok=False, refused=str(e)))); return 2
    print(json.dumps(r, ensure_ascii=False)); return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
