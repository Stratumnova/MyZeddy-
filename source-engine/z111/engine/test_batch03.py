"""Batch 03 (Zeddybase, approved by Zed 2026-12-26): run control and checkpoint reliability, the fast cases. Throwaway
sandboxes, fake /proc trees and in-process objects only: no model is trained here, no real process is signalled, nothing
outside /tmp is written. The training evidence (synthetic lessons, at most 200 per run) is zb-tools/b3_runs.py."""
import atexit, json, os, shutil, subprocess, sys, tempfile, types
from pathlib import Path
import numpy as np
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path[:0] = [str(E), str(REPO)]
import run_control as rc, proc_match as pm, curriculum_policy as cp
import use_prune as up
_tmp = []
def mktmp():
    d = tempfile.mkdtemp(prefix='zb-test-', dir='/tmp'); _tmp.append(d); return Path(d)
atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _tmp])
done = []
EXAM = 'z111/exam/sets/sbx-exam.json'

def sandbox():
    t = mktmp(); (t / 'z111').mkdir()
    shutil.copytree(E, t / 'z111/engine', ignore=shutil.ignore_patterns('__pycache__', '.release*'))
    shutil.copytree(REPO / 'src', t / 'src', ignore=shutil.ignore_patterns('__pycache__'))
    (t / 'z111/curriculum/plans').mkdir(parents=True); shutil.copy(REPO / cp.ACCEPTED_FILE, t / cp.ACCEPTED_FILE)
    (t / 'z111/exam/sets').mkdir(parents=True); shutil.copy(REPO / 'z111/exam/exam_g1.py', t / 'z111/exam/exam_g1.py')
    (t / EXAM).write_text(json.dumps(dict(packet='sbx', items=[dict(prompt='sbx-only exam question', answer='x', subject='s')])))
    tool(t, 'exam_catalog.py', 'init', check=True)
    run = json.loads((E / 'r12-run.json').read_text())
    run.update(run_id='sbx', run_dir=str(t / 'runs/sbx'), resource_name='sbx', lessons=0, stop_at=0, curriculum_file='', sets=[], g1_exams=[])
    (t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2))
    st = json.loads((E / 'z111-settings.json').read_text()); st.update(share_mode='owner', stop_share=0.5, space_share=0.25)
    (t / 'z111/engine/z111-settings.json').write_text(json.dumps(st, indent=2) + '\n')
    tool(t, 'make_release_audit.py', check=True); (t / 'runs').mkdir()
    return t
def tool(t, *a, check=False):
    r = subprocess.run([sys.executable, '-I', *a], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=180)
    if check: assert r.returncode == 0, (a, r.stdout, r.stderr)
    return r
def owner(t, *a): return subprocess.run([sys.executable, '-I', 'z111/engine/owner.py', *a], cwd=t, capture_output=True, text=True, timeout=180)
def py(t, code):
    return subprocess.run([sys.executable, '-I', '-c', 'import sys;sys.path[:0]=[".","../.."]\n' + code], cwd=t / 'z111/engine',
                          capture_output=True, text=True, timeout=180)
def attach(t, rows, exams=()):
    s = t / 'staged.json'; s.write_text(json.dumps(rows))
    return tool(t, 'release_curriculum.py', '--use', str(s), '--as', 'p1.json', *[x for e in exams for x in ('--exam', e)])
def files(d): return {p.relative_to(d).as_posix(): p.read_bytes() for p in Path(d).rglob('*') if p.is_file()} if Path(d).exists() else {}
copy = lambda n: [['1b-solo', chr(0x4e00 + i), chr(0x4e00 + i)] for i in range(n)]
LAUNCH = 'import trainer_candidate as tc,os\ntry:tc.launch(tc.RUN["run_dir"],tc.RELEASE)\nexcept (PermissionError,ValueError) as e:print("REFUSED",e)\nprint("RUNDIR",os.path.exists(tc.RUN["run_dir"]),"MAILBOX",tc.mailbox_dir().exists())'

# --- D01: stop_at validation -------------------------------------------------------------------------------------------
P = rc.stop_at_problem
assert 'unreleased template' in P(dict(lessons=0, stop_at=0))
for bad in (dict(lessons=100, stop_at=True), dict(lessons=100, stop_at=30), dict(lessons=100, stop_at=125), dict(lessons=100, stop_at=0),
            dict(lessons=100, stop_at='100'), dict(lessons=100, stop_at=100.0), dict(lessons=100), dict(lessons=100, stop_at=-25)):
    assert P(bad), bad
assert P(dict(lessons=100, stop_at=100)) is None and P(dict(lessons=200, stop_at=75)) is None
done.append('D01: stop_at must be a whole number (not bool/float/str), a multiple of 25, 0 < stop_at <= lessons; template refused')

# --- item 5: refusals before any run folder or mailbox -------------------------------------------------------------------
t = sandbox()
r = py(t, LAUNCH); assert 'REFUSED stop_at: the run file is the unreleased template' in r.stdout and 'RUNDIR False MAILBOX False' in r.stdout, r.stdout + r.stderr
r = tool(t, 'r12_launch.py', 'launch'); assert r.returncode != 0 and not (t / 'runs/sbx').exists() and not (t / 'runs/sbx-mailbox').exists(), r.stderr
assert attach(t, copy(50)).returncode == 0
acc = t / cp.ACCEPTED_FILE; keep = acc.read_bytes(); acc.write_bytes(keep + b' ')   # the plan no longer matches its release
r = py(t, LAUNCH); assert 'REFUSED accepted-answers.json changed' in r.stdout and 'RUNDIR False MAILBOX False' in r.stdout, r.stdout + r.stderr
acc.write_bytes(keep)
run = json.loads((t / 'z111/engine/r12-run.json').read_text()); run['stop_at'] = 30
(t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2) + '\n'); tool(t, 'make_release_audit.py', check=True)
r = py(t, LAUNCH); assert 'REFUSED stop_at: stop_at must be a multiple of 25' in r.stdout and 'RUNDIR False MAILBOX False' in r.stdout, r.stdout + r.stderr
r = tool(t, 'release_curriculum.py'); assert r.returncode != 0 and 'stop_at' in r.stderr, r.stderr   # release refuses it too
run['stop_at'] = 25; (t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2) + '\n'); tool(t, 'make_release_audit.py', check=True)
rd = t / 'runs/sbx'; rd.mkdir()
for s in (0, 25, 50): (rd / f'joint-{s:05d}.json').write_text('{}')                   # a run already past stop_at
before = files(rd); r = py(t, LAUNCH)
assert 'REFUSED stop_at 25 is below the last committed save 50' in r.stdout and 'MAILBOX False' in r.stdout and files(rd) == before, r.stdout + r.stderr
shutil.rmtree(rd)
done.append('item 5: template, changed plan, invalid stop_at (launch and release) and stop_at below the tip all refused; no run folder or mailbox made, an existing run untouched')

# --- owner controls in a sandbox (no trainer running) -------------------------------------------------------------------
run['stop_at'] = 50; (t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2) + '\n'); tool(t, 'make_release_audit.py', check=True)
r = owner(t, 'stop'); assert r.returncode != 0 and 'not running' in r.stderr, r.stderr
r = owner(t, 'stop', '--clear'); assert r.returncode != 0 and 'no stop request' in r.stderr, r.stderr
r = owner(t, 'sleep'); assert r.returncode != 0 and 'no pre-Sleep pause' in r.stderr, r.stderr
for bad in ('30', '75', '0', 'x'): r = owner(t, 'stop-at', bad); assert r.returncode != 0, (bad, r.stdout)
r = owner(t, 'stop-at', '25'); assert r.returncode == 0 and 'stop_at: 50 -> 25' in r.stdout, r.stdout + r.stderr
assert json.loads((t / 'z111/engine/r12-run.json').read_text())['stop_at'] == 25
r = py(t, 'import trainer_candidate as tc;tc.verify_release_integrity();print("MANIFEST-OK",tc.STOP_AT)'); assert 'MANIFEST-OK 25' in r.stdout, r.stdout + r.stderr
r = owner(t, 'presleep', 'on'); assert r.returncode == 0 and (rd / rc.PRESLEEP).is_file() and sorted(os.listdir(rd)) == [rc.PRESLEEP], r.stderr
src = (E / 'r12_launch.py').read_text(); assert 'run_control.OWNER_FILES' in src and rc.OWNER_FILES == (rc.PRESLEEP,)
(rd / 'stray.txt').write_text('x'); r = tool(t, 'r12_launch.py', 'launch'); assert r.returncode != 0 and 'not empty' in r.stderr, r.stderr
(rd / 'stray.txt').unlink()
st = json.loads(owner(t, 'status').stdout); assert st['stop_at'] == 25 and st['presleep_pause'] is True and st['waiting_before_sleep'] is None and st['stop_request'] is None
rc.write_atomic(rd / rc.STOP, dict(operator='Zed', action='stop', run_id='sbx', pid=1, pid_start='1', request_id='1-1'))   # left from an old process
r = py(t, LAUNCH); assert 'REFUSED a stop request from an earlier process' in r.stdout and 'MAILBOX False' in r.stdout, r.stdout + r.stderr
r = owner(t, 'stop', '--clear'); assert r.returncode == 0 and not (rd / rc.STOP).exists() and any(p.name.startswith('owner-stop-cleared-') for p in rd.iterdir()), r.stderr
r = owner(t, 'presleep', 'off'); assert r.returncode == 0 and not (rd / rc.PRESLEEP).exists()
o = (E / 'owner.py').read_text(); assert o.count("if waiting(): raise SystemExit('paused before a Sleep") == 3   # prune, set/watch, and set/watch again under the lock (Batch 04 C2)
done.append('owner: stop (not running), stop --clear, sleep (nothing waiting), stop-at (validated, published with the manifest, below-tip refused in code), presleep on/off/status; a stale stop request refuses the start until cleared')

# --- stop request identity ------------------------------------------------------------------------------------------------
x = dict(run_id='sbx', pid=42, pid_start='99', request_id='42-1')
assert rc.stop_for_me(x, 'sbx', 42, '99') and not rc.stop_for_me(x, 'other', 42, '99') and not rc.stop_for_me(x, 'sbx', 43, '99')
assert not rc.stop_for_me(x, 'sbx', 42, '100') and not rc.stop_for_me(x, 'sbx', 42, None) and not rc.stop_for_me(dict(invalid=True), 'sbx', 42, '99')
d = mktmp(); rc.write_atomic(d / rc.STOP, x); a = rc.consume_stop(d, 125, x)
assert a.name == 'owner-stop-done-00125-42-1.json' and not (d / rc.STOP).exists() and json.loads(a.read_text()) == x
rc.write_atomic(d / rc.STOP, x); b = rc.consume_stop(d, 125, x); assert b.name == 'owner-stop-done-00125-42-1.json.1' and a.exists()   # never overwritten
(d / rc.STOP).write_text('{not json'); assert rc.read_stop(d) == dict(invalid=True)
done.append('stop request: matched by run, PID and PID start time; consumed once into a new archive name (never overwritten); unreadable = invalid')

# --- pre-Sleep markers and approval (files only) --------------------------------------------------------------------------
d = mktmp()
for s in (0, 25, 50, 75): (d / f'joint-{s:05d}.json').write_text('{}')
mk = d / 'presleep-00100.json'; mk.write_text(json.dumps(dict(step=100, parent='p')))
assert rc.pending_presleep(d) == (100, mk) and 'no Sleep approval' in rc.approval_problem(d, mk, 'r')
good = dict(operator='Zed', action='run_sleep', run_id='r', step=100, marker=mk.name, marker_sha256=rc.digest(mk), parent='p')
rc.write_atomic(d / rc.APPROVAL, good); assert rc.approval_problem(d, mk, 'r') is None
for k, v in (('marker_sha256', '0' * 64), ('run_id', 'x'), ('step', 200), ('parent', 'q'), ('operator', 'GPT')):
    rc.write_atomic(d / rc.APPROVAL, dict(good, **{k: v})); assert k in rc.approval_problem(d, mk, 'r'), k
(d / 'presleep-00200.json').write_text('{}')
try: rc.pending_presleep(d); raise AssertionError('two markers past the tip accepted')
except rc.ControlError: pass
(d / 'presleep-00200.json').unlink(); (d / 'joint-00100.json').write_text('{}'); assert rc.pending_presleep(d) is None   # committed: not pending
(d / 'presleep-00100.npz').write_text('n'); rc.write_atomic(d / rc.APPROVAL, good)
moved = rc.archive_presleep(d, 100); assert sorted(moved) == ['owner-sleep-approval-done-00100.json', 'presleep-done-00100.json', 'presleep-done-00100.npz'], moved
w = (REPO / 'z111/exam/exam_watch.sh').read_text(); assert 'presleep' not in w and 'joint-$P.json' in w   # exams only after a committed (post-Sleep) save
done.append('pre-Sleep: one pending marker past the tip (two refused), approval bound to marker digest, step, run, parent and Zed; committed marker archived with its approval; the exam watcher reads joints only')

# --- process matching (fake /proc) -----------------------------------------------------------------------------------------
root = mktmp(); repo = root / 'repo'; (repo / 'z111/engine').mkdir(parents=True); (repo / 'z111/exam').mkdir()
(repo / 'z111/engine/r12_launch.py').write_text('#'); other = root / 'other'; (other / 'z111/engine').mkdir(parents=True)
(other / 'z111/engine/r12_launch.py').write_text('#'); (root / 'link.py').symlink_to(repo / 'z111/engine/r12_launch.py')
proc = root / 'proc'; T = 'z111/engine/r12_launch.py'
def fake(pid, argv, cwd, start='500'):
    p = proc / str(pid); p.mkdir(parents=True, exist_ok=True)
    (p / 'cmdline').write_bytes(b'\0'.join(a.encode() for a in argv) + b'\0')
    (p / 'stat').write_text(f'{pid} (python3) S ' + ' '.join(['0'] * 18) + f' {start} 0 0')
    if cwd is not None: os.symlink(cwd, p / 'cwd')
cases = {101: (['python3', '-I', 'r12_launch.py', 'launch'], repo / 'z111/engine', 'confirmed'),          # bare, from the engine folder
         102: (['python3', '-I', T, 'launch'], repo, 'confirmed'),
         103: (['python3', './r12_launch.py', 'launch'], repo / 'z111/engine', 'confirmed'),
         104: (['/usr/bin/python3', str(repo / T), 'launch'], root, 'confirmed'),
         105: (['python3', '../engine/r12_launch.py'], repo / 'z111/exam', 'confirmed'),
         106: (['python3', str(root / 'link.py')], root, 'confirmed'),                                     # symlink to this repo's file
         107: (['python3', '-I', 'r12_launch.py', 'launch'], other / 'z111/engine', None),                  # another repo's copy
         108: (['python3', '-I', 'r12_launch.py', 'launch'], None, 'ambiguous'),                            # cwd unreadable, same name
         109: (['python3', 'something_else.py'], None, None),
         110: (['python3', '-c', 'import r12_launch'], repo / 'z111/engine', None),
         111: (['python3', 'tool.py', T], repo, None)}                                                     # target only a later argument
for pid, (argv, cwd, _) in cases.items(): fake(pid, argv, cwd)
for pid, (argv, cwd, want) in cases.items(): assert pm.classify(repo, T, 'python', pid, proc) == want, (pid, argv, pm.classify(repo, T, 'python', pid, proc))
c, a = pm.scan(repo, T, 'python', proc); assert sorted(c) == [101, 102, 103, 104, 105, 106] and a == [108], (c, a)
assert pm.still_same(repo, T, 'python', 101, '500', proc)
(proc / '101/stat').write_text('101 (python3) S ' + ' '.join(['0'] * 18) + ' 777 0 0'); assert not pm.still_same(repo, T, 'python', 101, '500', proc)   # PID reused
done.append('process matching: bare, ./, relative, absolute and symlinked forms confirmed by real path; other repo, -c, later-argument and other names never; unreadable cwd ambiguous only for the same file name; reused PID caught')

# --- use_prune: a refused prune restores values AND order ----------------------------------------------------------------
keys = ['r:5:1', 'r:5:2', 'o:5:3', 'r:5:4']
params = {k: np.array([0.1 * (i + 1)]) for i, k in enumerate(keys)}
om = {k: np.array([1. + i]) for i, k in enumerate(reversed(keys))}; ov = {k: np.array([2. + i]) for i, k in enumerate(keys[1:] + keys[:1])}
m = types.SimpleNamespace(params=params, edges=lambda: None); o = types.SimpleNamespace(m=om, v=ov)
ids = (id(params), id(om), id(ov)); before = [(list(x), [x[k].copy() for k in x]) for x in (params, om, ov)]
real_ev, real_act = up._ev, up._active
up._ev = lambda m, e, s, p: (1.0 + 0.1 * (len(keys) - len(m.params)), 1, frozenset({0}))   # the step-by-step check misses the loss
up._active = lambda m, e, s: set()
try:
    up.use_prune(m, o, [([1, 2, 3], 1)]); raise AssertionError('prune should be refused')
except RuntimeError as e: assert 'refused and undone' in str(e)
finally: up._ev, up._active = real_ev, real_act
after = [(list(x), [x[k] for k in x]) for x in (params, om, ov)]
assert (id(m.params), id(o.m), id(o.v)) == ids and [b[0] for b in before] == [a[0] for a in after]
assert all(np.array_equal(p, q) for b, a in zip(before, after) for p, q in zip(b[1], a[1]))
done.append('use_prune refused: params, Adam m and v restored with their values and their own original order, same dict objects')

for x in done: print('PASS', x)
print(f'{len(done)} checks passed')
