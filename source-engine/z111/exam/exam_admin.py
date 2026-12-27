"""Sealed set exam: administration, verification and recovery (Zeddybase, 2026-12-27). Platform-neutral: plain Python
calls, no subprocess, no shell, no daemon. The PIT watcher, the owner and an Android foreground service call the same API.
It never trains, never changes a model, checkpoint, plan, settings or exam, and never deletes anything.

Python API (import this file; every function takes the repo root):
  identity(repo, step)       -> dict   verify the committed Sleep save `step` (chain, joint/neural/governance digests,
                                       seed, plan binding), the sealed catalog and the exact administrations scheduled as
                                       of that boundary (every set of the run file that ends at or before `step`, in
                                       order). Raises ExamRefused.
  verify(repo, step)         -> dict   state of the published result: committed | missing | partial | broken | stale,
                                       ok True only for committed. Reads only; never loads the model.
  administer(repo, step, examine=None, _fault=None) -> dict
                                       committed and current: nothing done (already=True, idempotent).
                                       missing / partial / broken: earlier leftovers are moved (never deleted) into
                                       <run>-exam/broken/<step>-<n>/, the exam is computed (exam_g1.administer, unchanged
                                       metrics) and published through a durable marker; stale: refused, nothing changed.
  recover(repo, examine=None) -> dict  administer every scheduled Sleep save up to the latest save that is not committed.
  evidence_problem(repo)     -> str|None
                                       the reason a continuation must refuse (any Sleep save up to the latest save without
                                       a committed, current, verified exam), or None. Used by the trainer's preflight.
Publication (per Sleep save NNNNN, in <run>-exam/):
  admin-NNNNN.json           marker: state prepared -> committed, identity, identity_sha256, sha256 of every file below
  exam-g1-NNNNN.json / .md   the public report: counts only, NEVER a question, answer or model output (apps, exports, MCP)
  private/exam-g1-NNNNN.private.json   the private diagnostics (up to 5 wrong answers per subject, as exam_g1 kept them):
                                       never shown by an app or export
Order: marker prepared (fsync) -> each file written to a temporary name, fsynced, renamed, folder fsynced -> marker
committed (fsync). A result counts only when its marker is committed, every file matches its digest and the identity equals
the boundary's current identity. Locks: the release lock SHARED (a trainer may run; no release, rollback or settings change
can happen meanwhile) and <run>-exam/.admin.lock exclusive (one administration at a time). Exit 0 / 2 refused / 3 not ok.
CLI: python3 -I z111/exam/exam_admin.py identity|verify|administer STEP  |  recover  |  evidence"""
import hashlib, json, os, re, stat, sys, time
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
VERSION = 3
SET = 100


class ExamRefused(Exception): pass


def _engine(repo):
    e = str(Path(repo) / 'z111/engine')
    if e not in sys.path: sys.path.insert(0, e)
    import run_control as rnc, release_journal as rj, curriculum_policy as cpol, rollback as rb
    return rnc, rj, cpol, rb


def _sha(b): return hashlib.sha256(b).hexdigest()
def _canon(x): return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
def _now(): return time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())


def _load(repo):
    repo = Path(repo); e = repo / 'z111/engine'
    run = json.loads((e / 'r12-run.json').read_text()); st = json.loads((e / 'z111-settings.json').read_text())
    rd = Path(run['run_dir']); return run, st, rd, rd.parent / (rd.name + '-exam')


def _regular(p):
    """bytes of a regular file, None if absent; a link or anything else refuses."""
    try: s = os.lstat(p)
    except FileNotFoundError: return None
    if not stat.S_ISREG(s.st_mode): raise ExamRefused(f'{Path(p).name}: not a regular file (a link or folder); never followed')
    return Path(p).read_bytes()


def scheduled(run, step):
    """The administrations scheduled as of Sleep save `step`: the exam of every set of the run file ending at or before it."""
    if type(step) is not int or step <= 0 or step % SET: raise ExamRefused(f'{step}: a set exam is given only at a Sleep save (a multiple of {SET})')
    sets = run.get('sets') or []; out = []
    for k, s in enumerate(sets):
        if not isinstance(s, dict) or s.get('set') != f'set{k + 1}' or s.get('start') != k * SET + 1: raise ExamRefused('the run file sets are not in order (set1 1-100, set2 101-200, ...)')
        end = s.get('end')
        if type(end) is not int: raise ExamRefused(f'{s["set"]}: no end lesson')
        if end <= step:
            if end % SET == 0 and not s.get('exam'): raise ExamRefused(f'{s["set"]} ends with a Sleep but names no sealed exam')
            if s.get('exam'): out.append(s['exam'])
    if not any(s.get('end') == step for s in sets) or not out: raise ExamRefused(f'no set of the run file ends at {step}: nothing is scheduled there')
    return out


def identity(repo, step, _chain=None):
    repo = Path(repo); rnc, rj, cpol, rb = _engine(repo); run, st, rd, out = _load(repo)
    for p, w in ((rd, 'the run folder'), (out, 'the exam folder'), (rd.parent, 'the runs folder')):
        if p.is_symlink(): raise ExamRefused(f'{w} is a symlink; never followed')
    why = rnc.rollback_problem(rd)
    if why: raise ExamRefused(why)
    if rj.pending(repo / 'z111/engine'): raise ExamRefused('an unfinished release journal exists: release_curriculum.py --recover first')
    files = scheduled(run, step)
    try: _, listed, cat = cpol.load_catalog(repo)
    except cpol.CurriculumError as e: raise ExamRefused(f'sealed catalog: {e}')
    if run.get('sealed_catalog_sha256') != cat: raise ExamRefused('the sealed exam catalog changed since the release')
    sched = []
    for f in files:
        if f not in listed: raise ExamRefused(f'scheduled exam {f} is not in the sealed catalog')
        raw = _regular(repo / f)
        if raw is None or _sha(raw) != listed[f]: raise ExamRefused(f'scheduled exam {f} does not match its sealed digest')
        why = cpol.schema_problem(raw, f)
        if why: raise ExamRefused(why)
        sched.append(dict(file=f, sha256=listed[f]))
    try: c = _chain if _chain is not None else rb.chain(rd)
    except rb.Refused as e: raise ExamRefused(str(e))
    hit = [x for x in c if x['step'] == step]
    if not hit: raise ExamRefused(f'{step} is not a committed save of this run')
    try: meta = rb.save_meta(rd, step)
    except (OSError, ValueError, KeyError) as e: raise ExamRefused(f'save {step}: unreadable neural file ({type(e).__name__})')
    if meta.get('step') != step: raise ExamRefused(f'save {step}: its neural file says step {meta.get("step")}')
    if meta.get('seed') != st.get('seed'): raise ExamRefused(f'save {step} has seed {meta.get("seed")}, the settings seed {st.get("seed")}')
    dh = meta.get('data_hash')
    if dh != run.get('curriculum_sha256') and not any(p.get('sha256') == dh and step <= p.get('lessons_kept', -1) for p in run.get('lineage', [])):
        raise ExamRefused(f'save {step} is not bound to the released plan or its lineage')
    return dict(kind='zeddybase-exam-identity', version=VERSION, run_id=rd.name, step=step, seed=meta.get('seed'), joint_sha=hit[0]['joint_sha'],
                neural_sha=hit[0]['neural_sha'], governance_sha=hit[0]['governance_sha'], plan_sha256=dh, schedule=sched,
                pass_line=_exam_g1(repo).PASS)


def _exam_g1(repo):
    import importlib.util
    s = importlib.util.spec_from_file_location('exam_g1_lib', Path(repo) / 'z111/exam/exam_g1.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def _names(step): return dict(marker=f'admin-{step:05d}.json', json=f'exam-g1-{step:05d}.json', md=f'exam-g1-{step:05d}.md', private=f'private/exam-g1-{step:05d}.private.json')


def _inspect(out, step, ident):
    """(state, reason, present files). committed / missing / partial / broken / stale."""
    n = _names(step); present = {k: _regular(out / v) for k, v in n.items()}
    if (out / 'private').is_symlink(): raise ExamRefused('the private exam folder is a symlink; never followed')
    have = [k for k, v in present.items() if v is not None]
    if not have: return 'missing', 'no published exam', have
    if present['marker'] is None: return 'partial', 'report files without a publication marker (interrupted or written by an older tool)', have
    try: mk = json.loads(present['marker'])
    except ValueError: return 'broken', 'the publication marker is not readable JSON', have
    if not isinstance(mk, dict) or mk.get('kind') != 'zeddybase-exam-publication': return 'broken', 'the publication marker is not one this tool wrote', have
    if mk.get('state') != 'committed': return 'partial', f'publication marker state {mk.get("state")!r} (interrupted)', have
    mi = mk.get('identity')
    if not isinstance(mi, dict) or mk.get('identity_sha256') != _sha(_canon(mi)): return 'broken', 'the marker identity does not match its digest', have
    want = mk.get('files')
    if not isinstance(want, dict) or set(want) != {'json', 'md', 'private'}: return 'broken', 'the marker does not list the report files', have
    for k, h in want.items():
        if present[k] is None: return 'broken', f'{n[k]} is missing', have
        if _sha(present[k]) != h: return 'broken', f'{n[k]} does not match its recorded digest', have
    try: rep = json.loads(present['json'])
    except ValueError: return 'broken', 'the report is not readable JSON', have
    if rep.get('identity_sha256') != mk['identity_sha256'] or rep.get('step') != step: return 'broken', 'the report and its marker disagree', have
    pk = rep.get('packets')
    if not isinstance(pk, dict) or any(not isinstance(p, dict) or any(not isinstance(v, dict) or 'wrong' in v for v in p.values()) for p in pk.values()):
        return 'broken', 'the public report is malformed or holds raw exam items', have
    if ident is not None and mi != ident: return 'stale', 'a committed result for another identity of this boundary (another branch or another schedule)', have
    return 'committed', 'published, verified and current', have


def verify(repo, step, _chain=None):
    run, st, rd, out = _load(repo)
    try: ident = identity(repo, step, _chain)
    except ExamRefused as e: return dict(ok=False, step=step, state='refused', reason=str(e))
    state, why, _ = _inspect(out, step, ident)
    return dict(ok=state == 'committed', step=step, state=state, reason=why, identity_sha256=_sha(_canon(ident)))


def _fsync_dir(d):
    fd = os.open(d, os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)


def _write(path, data):
    path = Path(path); tmp = path.parent / f'.ea-{path.name}.{os.getpid()}.tmp'
    with open(tmp, 'wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path); _fsync_dir(path.parent)


def _default_examine(repo, rd, step):
    e = str(Path(repo) / 'z111/engine')
    if e not in sys.path: sys.path.insert(0, e)
    import trainer_candidate as tc
    from completion_candidate import observe
    m, _, _ = tc.Trainer.load_neural(rd / f'neural-{step:05d}.npz'); E = m.edges()

    def forced(prompt, answer):   # exactly exam_g1.py (Zeddy Grade 1): every answer byte and the stop as the top choice
        a = list(answer.encode()) + [256]; h = {}; z = {}
        for b in prompt.encode(): h, z = m.tick(b, h, E)
        right = []
        for i, t in enumerate(a):
            right.append(max(range(257), key=lambda k: z.get(k, 0.)) == t)
            if i < len(a) - 1: h, z = m.tick(t, h, E)
        return right

    def examine(it):
        want = it['answer'].encode(); r = forced(it['prompt'], it['answer'])
        o = observe(m, it['prompt'].encode(), max(24, len(want) + 8))
        return o.raw == want and o.terminated, r, o.raw
    return m, examine


def _compute(repo, rd, step, ident, examine):
    g = _exam_g1(repo); files = [s['file'] for s in ident['schedule']]
    m = None
    if examine is None: m, examine = _default_examine(repo, rd, step)
    parts, body = g.administer(files, examine, read=lambda f: (Path(repo) / f).read_bytes())
    wrong = {k: {s: v.pop('wrong') for s, v in p.items()} for k, p in parts['packets'].items()}   # private: raw items never in the public report
    isha = _sha(_canon(ident))
    weights = len(m.params) if m is not None else None; memory = sum(1 for k in m.params if k[0] == 'r') if m is not None else None
    summary = dict(step=step, weights=weights, memory=memory, pass_line=g.PASS, **parts)
    summary.update(report_version=VERSION, identity=ident, identity_sha256=isha)
    md = [f"# {ident['run_id']} set exam at lesson {step} (seed {ident['seed']})", '', f"weights {weights}, memory {memory}, pass line {int(g.PASS * 100)}% free answers",
          f"administrations {len(parts['administrations'])}, questions asked {parts['administered_items']}, distinct questions {parts['unique_exam_items']}", ''] + body \
        + ['', f'identity {isha[:16]} (save {ident["joint_sha"][:12]}); published by exam_admin.py; questions and answers are never shown here']
    priv = dict(kind='zeddybase-exam-private', step=step, identity_sha256=isha, wrong=wrong,
                note='private diagnostics: sealed questions, answers and model outputs; never shown by an app, export or MCP report')
    return ((json.dumps(summary, ensure_ascii=False, indent=1)).encode(), ('\n'.join(md)).encode(),
            (json.dumps(priv, ensure_ascii=False, indent=1)).encode(), summary)


def _quarantine(out, step, have):
    """Move earlier leftovers of this boundary aside, never deleting. Returns the folder or None."""
    if not have: return None
    n = _names(step); b = out / 'broken'
    if b.is_symlink(): raise ExamRefused('the broken-results folder is a symlink; never followed')
    b.mkdir(exist_ok=True); k = 1
    while (b / f'{step:05d}-{k}').exists() or (b / f'{step:05d}-{k}').is_symlink(): k += 1
    d = b / f'{step:05d}-{k}'; d.mkdir(); _fsync_dir(b)
    for key in have:
        src = out / n[key]; os.rename(src, d / Path(n[key]).name); _fsync_dir(d); _fsync_dir(src.parent)
    return d


class _Locks:
    def __init__(self, repo, out): self.repo = Path(repo); self.out = out; self.rl = self.al = None
    def __enter__(self):
        rnc, rj, cpol, rb = _engine(self.repo); import fcntl
        try: self.rl = rj.Lock(self.repo / 'z111/engine', shared=True).__enter__()
        except rj.ReleaseError as e: raise ExamRefused(f'release lock: {e}')
        try:
            if self.out.is_symlink(): raise ExamRefused('the exam folder is a symlink; never followed')
            self.out.mkdir(exist_ok=True)
            if (self.out / '.admin.lock').is_symlink(): raise ExamRefused('the administration lock is a symlink')
            self.al = open(self.out / '.admin.lock', 'a')
            try: fcntl.flock(self.al, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError: raise ExamRefused('another exam administration is running')
        except BaseException: self.__exit__(); raise
        return self
    def __exit__(self, *a):
        if self.al: self.al.close(); self.al = None
        if self.rl: self.rl.__exit__(None, None, None); self.rl = None


def administer(repo, step, examine=None, _fault=None, _chain=None):
    def fault(s):
        if _fault == s: raise RuntimeError(f'test fault at {s}')
    repo = Path(repo); run, st, rd, out = _load(repo)
    with _Locks(repo, out):
        ident = identity(repo, step, _chain)
        state, why, have = _inspect(out, step, ident)
        if state == 'committed': return dict(ok=True, step=step, already=True, state=state, identity_sha256=_sha(_canon(ident)))
        if state == 'stale': raise ExamRefused(f'exam {step}: {why}; it is kept unchanged (a rollback archives a branch\'s results): ask Zed')
        moved = _quarantine(out, step, have)
        jb, mb, pb, summary = _compute(repo, rd, step, ident, examine)
        n = _names(step); isha = _sha(_canon(ident))
        mk = dict(kind='zeddybase-exam-publication', version=VERSION, state='prepared', step=step, identity=ident, identity_sha256=isha,
                  files=dict(json=_sha(jb), md=_sha(mb), private=_sha(pb)), time=_now(), quarantined=moved.name if moved else None)
        _write(out / n['marker'], (json.dumps(mk, indent=1) + '\n').encode()); fault('prepared')
        (out / 'private').mkdir(exist_ok=True)
        _write(out / n['private'], pb); _write(out / n['json'], jb); fault('half'); _write(out / n['md'], mb); fault('published')
        mk['state'] = 'committed'; mk['committed'] = _now(); _write(out / n['marker'], (json.dumps(mk, indent=1) + '\n').encode())
        state, why, _ = _inspect(out, step, ident)
        if state != 'committed': raise ExamRefused(f'exam {step} did not verify after publication ({state}: {why}); retry')
    totals = {k: {s: dict((x, v[x]) for x in ('n', 'free', 'forced', 'first', 'stop')) for s, v in p.items()} for k, p in summary['packets'].items()}
    return dict(ok=True, step=step, already=False, state='committed', identity_sha256=isha, quarantined=str(moved) if moved else None, totals=totals)


def _sleep_saves(repo):
    run, st, rd, out = _load(repo); rnc, rj, cpol, rb = _engine(repo)
    if not rd.is_dir() or not list(rd.glob('joint-*.json')): return [], None
    try: c = rb.chain(rd)
    except rb.Refused as e: raise ExamRefused(str(e))
    return [x['step'] for x in c if x['step'] > 0 and x['step'] % SET == 0], c


def recover(repo, examine=None):
    steps, c = _sleep_saves(repo); res = []
    for s in steps: res.append(administer(repo, s, examine, _chain=c))
    return dict(ok=True, results=res)


def evidence_problem(repo):
    try: steps, c = _sleep_saves(repo)
    except ExamRefused as e: return f'exam evidence cannot be checked: {e}'
    for s in steps:
        v = verify(repo, s, _chain=c)
        if not v['ok']: return f'the sealed exam of Sleep save {s} is not published and verified ({v["state"]}: {v["reason"]}): exam_admin.py recover first'
    return None


def main(a):
    try:
        if len(a) == 2 and a[0] in ('identity', 'verify', 'administer') and a[1].isdigit():
            s = int(a[1])
            if a[0] == 'identity': r = dict(ok=True, identity=identity(REPO, s))
            elif a[0] == 'verify': r = verify(REPO, s)
            else: r = administer(REPO, s)
        elif a == ['recover']: r = recover(REPO)
        elif a == ['evidence']: w = evidence_problem(REPO); r = dict(ok=w is None, problem=w)
        else: raise ExamRefused('usage: identity|verify|administer STEP | recover | evidence')
    except ExamRefused as e: print(json.dumps(dict(ok=False, refused=str(e)))); return 2
    print(json.dumps(r, ensure_ascii=False)); return 0 if r.get('ok') else 3


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
