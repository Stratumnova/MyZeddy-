"""Batch 04 (Zeddybase, approved by Zed 2026-12-26): separation and the remaining control fixes, fast cases. Throwaway
sandboxes, fake /proc and sysfs files only. No model is trained, no real process is signalled, no other line is read.
The 25-lesson synthetic start check (owner.py start, watcher, report labels) is zb-tools/b04/b4_runs.py."""
import atexit, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path[:0] = [str(E), str(REPO)]
import run_control as rc, curriculum_policy as cp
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
def snap(t):
    return {p.relative_to(t).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in t.rglob('*')
            if p.is_file() and '__pycache__' not in p.parts and '.release' not in p.name and not p.name.endswith('.launch.log')}
copy = lambda n, off=0: [['1b-solo', chr(0x4e00 + off + i), chr(0x4e00 + off + i)] for i in range(n)]
LAUNCH = 'import trainer_candidate as tc,os\ntry:tc.launch(tc.RUN["run_dir"],tc.RELEASE)\nexcept (PermissionError,ValueError) as e:print("REFUSED",e)'

# --- a run paused before the Sleep of lesson 100 (marker files only; nothing trains) -----------------------------------
t = sandbox(); s = t / 'staged.json'; s.write_text(json.dumps(copy(100)))
tool(t, 'release_curriculum.py', '--use', str(s), '--as', 'p1.json', '--exam', EXAM, check=True)
rd = t / 'runs/sbx'; rd.mkdir()
for k in (0, 25, 50, 75): (rd / f'joint-{k:05d}.json').write_text('{}')
mk = rd / 'presleep-00100.json'; mk.write_text(json.dumps(dict(kind='pre-sleep', step=100, parent='p')))
rc.write_atomic(rd / rc.APPROVAL, dict(operator='Zed', action='run_sleep', run_id='sbx', step=100, marker=mk.name, marker_sha256=rc.digest(mk), parent='p'))
assert rc.waiting_problem(rd) and 'lesson 100' in rc.waiting_problem(rd)

# --- B3-R1: stop_at below the waiting Sleep ------------------------------------------------------------------------------
before = snap(t)
r = owner(t, 'stop-at', '75'); assert r.returncode != 0 and 'below the waiting Sleep of lesson 100' in r.stderr, r.stdout + r.stderr
assert snap(t) == before, 'a refused stop-at changed something'
run = json.loads((t / 'z111/engine/r12-run.json').read_text()); run['stop_at'] = 75                 # set behind the tools' back
(t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2) + '\n'); tool(t, 'make_release_audit.py', check=True)
before = snap(t); r = py(t, LAUNCH)
assert 'REFUSED stop_at 75 is below the waiting Sleep of lesson 100' in r.stdout and snap(t) == before, r.stdout + r.stderr
run['stop_at'] = 100; (t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2) + '\n'); tool(t, 'make_release_audit.py', check=True)
r = owner(t, 'stop-at', '100'); assert r.returncode == 0, r.stderr                                     # equal: allowed
src = (E / 'trainer_candidate.py').read_text()
assert src.index('below the waiting Sleep of lesson {pend[0]}: its approved Sleep') < src.index('t=Trainer()\n        if RUN.get("birth_from"):t.birth(RUN["birth_from"])\n        t.bind_curriculum()')
done.append('B3-R1: stop_at below a waiting Sleep refused by owner.py stop-at and at launch (preflight and _launch), nothing changed; equal allowed')

# --- B3-R2: nothing may change the plan or settings a waiting snapshot is bound to --------------------------------------
p2 = t / 'pack.json'; p2.write_text(json.dumps(copy(25, 300)))
before = snap(t)
r = tool(t, 'release_curriculum.py'); assert r.returncode != 0 and 'pre-Sleep pause is waiting at lesson 100' in r.stderr, r.stderr
for extra in (['--exam', EXAM], ['--keep-all']):   # replacing lessons 76-100 (needs set 1's exam), or appending after 100
    r = tool(t, 'continue_pack.py', str(p2), 'p2', *extra)
    assert r.returncode != 0 and 'pre-Sleep pause is waiting at lesson 100' in r.stderr, (extra, r.stdout, r.stderr)
r = tool(t, 'release_curriculum.py', '--use', str(s), '--as', 'p3.json', '--exam', EXAM); assert r.returncode != 0
for a in (('set', 'stop_share', '0.4'), ('watch', 'add', 'i:115:13'), ('prune',)):
    r = owner(t, *a); assert r.returncode != 0 and 'paused before a Sleep' in r.stderr, (a, r.stderr)
assert snap(t) == before, sorted(k for k in set(before) | set(snap(t)) if before.get(k) != snap(t).get(k))
done.append('B3-R2: release, re-release, continue_pack (with and without --keep-all), set, watch and prune all refused while a Sleep waits; every byte kept (marker, approval, plan, settings, run file, manifest)')

# --- honest owner start: a refused start says why and starts nothing else ----------------------------------------------
t2 = sandbox(); r = owner(t2, 'start')
assert r.returncode != 0 and 'launch refused' in r.stderr and 'unreleased template' in r.stderr, r.stdout + r.stderr
assert not (t2 / 'runs/sbx').exists() and not (t2 / 'runs/sbx-mailbox').exists()
st = json.loads(owner(t2, 'status').stdout); assert st['running'] is False and st['exam_watcher'] is False and st['trainer_started'] is None
r = owner(t2, 'start-watcher'); assert r.returncode != 0 and 'not started' in r.stderr
done.append('owner.py start: a refused launch reports its reason, makes no run folder or mailbox and starts no exam watcher; start-watcher refuses without a confirmed trainer')

# --- the app and the Workshop change nothing themselves --------------------------------------------------------------------
APP = REPO / 'z111/app/pit'
def app(*a): return json.loads(subprocess.run([sys.executable, '-I', str(APP / 'myzeddy_app.py'), *a], capture_output=True, text=True, timeout=120).stdout.strip().splitlines()[-1])
def ws(*a): return json.loads(subprocess.run([sys.executable, '-I', str(APP / 'workshop.py'), *a], capture_output=True, text=True, timeout=120).stdout.strip().splitlines()[-1])
x = app('ctl', 'pause'); assert x['ok'] is False and 'switched off' in x['msg']
x = app('ctl', 'stop'); assert x['ok'] is False and 'not running' in x['msg'], x          # owner.py's own answer, passed on
x = app('stop-waiter', 'zeddybase', '25'); assert x['ok'] is False
x = app('status'); c = x['control']
assert c['trainer_confirmed'] == [] and c['waiting_before_sleep'] is None and c['stop_request'] is None and c['owner'].startswith('owner.py'), c
for cmd in (('release', 'zeddybase'), ('run-new', 'r99', 'zeddybase'), ('queue-runner',), ('prune-at-resume', 'zeddybase'),
            ('owner-clear', 'zeddybase', 'owner-pause.json'), ('growth-decide', 'zeddybase', 'allow'), ('setting', 'zeddybase', 'k', 'v'),
            ('switch', 'zeddybase', 'k', 'v'), ('inbox-unpack', 'x'), ('preflight', 'zeddybase'), ('continue-apply', 'zeddybase')):
    y = ws(*cmd); assert y.get('ok') is False and 'switched off in Zeddybase' in y.get('msg', ''), (cmd, y)
o = ws('overview'); assert 'error' not in o, o
app_src = (APP / 'myzeddy_app.py').read_text(); ctl = app_src.split('def cmd_ctl')[1].split('def main')[0]
assert 'os.kill' not in ctl and 'signal.' not in ctl and "owner + ['start']" in ctl and "owner + ['stop']" in ctl
assert 'pm.scan(REPO' in app_src.split('def launch_procs')[1].split('def control_state')[0]
done.append('app: Run/Stop go through owner.py (its answer shown), Pause and the stop waiter off, no signal sent by the app, process identity from proc_match, control state shown; Workshop: every write refused (11 commands), reading kept')

# --- S7: the resource guard (fake sysfs and /proc; run in a child so affinity and signals stay there) --------------------
g = mktmp(); child = g / 'guard_test.py'
child.write_text(r'''
import os, sys, json
from pathlib import Path
sys.path.insert(0, sys.argv[1]); T = Path(sys.argv[2])
import src.core.ab_resource as ab
wl, wu, cc = T / "wake_lock", T / "wake_unlock", T / "min_cpus"
wl.write_text(""); wu.write_text(""); cc.write_text("2")
ab.WL, ab.WU, ab.CC = str(wl), str(wu), str(cc)
own = T / "repo/z111/engine/r12_launch.py"; own.parent.mkdir(parents=True); own.write_text("#")
other = T / "other/z111/engine/r12_launch.py"; other.parent.mkdir(parents=True); other.write_text("#")
proc = T / "proc"
def fake(pid, argv, cwd=None):
    p = proc / str(pid); p.mkdir(parents=True)
    (p / "cmdline").write_bytes(b"\0".join(a.encode() for a in argv) + b"\0")
    if cwd: os.symlink(cwd, p / "cwd")
fake(201, ["python3", "-I", "z111/engine/r12_launch.py", "launch"], T / "repo")            # this repo's own trainer: not foreign
fake(202, ["bash", "z111/exam/exam_watch.sh"], T / "repo")                               # not a python trainer
assert ab.foreign_trainers(own, proc, wl) == []
fake(203, ["python3", "-I", "z111/engine/r12_launch.py", "launch"], T / "other")           # another line's trainer
r = ab.foreign_trainers(own, proc, wl); assert len(r) == 1 and "another trainer" in r[0], r
fake(204, ["python3", "r12_launch.py", "launch"])                                          # unreadable folder: counted
assert len(ab.foreign_trainers(own, proc, wl)) == 2
wl.write_text("PowerManagerService pit-zeddy-ab")                                       # an earlier line holds its wake lock
assert any("pit-zeddy-ab" in x for x in ab.foreign_trainers(own, T / "empty", wl))
lock = T / "repo/benchmarks/core-ab"
g = ab.ABResourceGuard("sbx", sorted(os.sched_getaffinity(0))[0], lock, own_script=own)
try: g.acquire(); raise AssertionError("acquired while another line holds the phone")
except RuntimeError as e: assert "shared hardware busy" in str(e) and "nothing was" in str(e)
g.release()
assert cc.read_text() == "2" and wu.read_text() == "" and not list(lock.glob(".track_*")), "a refused acquire changed shared state"
wl.write_text("")
g = ab.ABResourceGuard("sbx", sorted(os.sched_getaffinity(0))[0], lock, own_script=own); g.acquire()
assert cc.read_text() == "4" and wl.read_text() == "pit-zeddybase-ab" and ab.LOCK_NAME == "pit-zeddybase-ab"
wl.write_text("pit-zeddy-ab")                                                            # another line started meanwhile
g.release()
assert cc.read_text() == "4", "core control restored while another line runs"
assert wu.read_text() == "pit-zeddybase-ab", "only Zeddybase's own wake lock is released"
wl.write_text(""); g = ab.ABResourceGuard("sbx", sorted(os.sched_getaffinity(0))[0], lock, own_script=own); g.acquire(); g.release()
assert cc.read_text() == "2", "core control restored once no other line runs"
print("GUARD-OK")
''')
r = subprocess.run([sys.executable, '-I', str(child), str(REPO), str(g)], capture_output=True, text=True, timeout=120)
assert r.returncode == 0 and 'GUARD-OK' in r.stdout, r.stdout + r.stderr
done.append('resource guard: own wake lock; refuses while another line trains (its wake lock, its launcher, or an unreadable one) and changes nothing; never restores core control while another line runs; restores it after')

# --- S3, S9: own-run tools and labels ------------------------------------------------------------------------------------
t3 = sandbox(); shutil.copytree(REPO / 'z111/exam', t3 / 'z111/exam', dirs_exist_ok=True)
r = subprocess.run([sys.executable, '-I', 'z111/exam/sleep_review.py'], cwd=t3, capture_output=True, text=True, timeout=120)
assert r.returncode == 0 and 'No launch log yet (sbx.launch.log)' in r.stdout, r.stdout + r.stderr
rev = json.loads((t3 / 'records/xray/sleep-review.json').read_text()); assert rev == {'sbx': []}, rev
for f in ('tracker.py', 'exam_g1.py', 'context_retention.py', 'sleep_review.py'):
    x = (REPO / 'z111/exam' / f).read_text()
    for bad in ('seed 28', 'zeddy111 tracker', 'zeddy111 set exam', 'zeddyzero', 'live-runs/zeddy111'):
        assert bad not in x, (f, bad)
w = (REPO / 'z111/exam/exam_watch.sh').read_text(); assert 'cd "$(dirname "$0")/../.."' in w and '/var/local/pit' + '/lab' not in w
done.append('Sleep review reads only its own run (an honest empty report before the birth); report labels come from the run and the save; the watcher runs in its own repo')

# --- S2: the archive ----------------------------------------------------------------------------------------------------
man = json.loads((REPO / 'archive/s26-s28-materials/MANIFEST.json').read_text()); assert len(man['files']) == 26
for x in man['files']:
    assert not (REPO / x['was']).exists() and hashlib.sha256((REPO / x['now']).read_bytes()).hexdigest() == x['sha256'] == x['origin_sha256']
_, listed, _ = cp.load_catalog(REPO); assert len(listed) == 17, len(listed)          # every sealed exam still catalogued
assert sorted(p.name for p in (REPO / 'z111/curriculum/sets').glob('*.json')) == ['set1.json']
done.append('materials: 26 files archived byte-identical to the origin with their provenance; Set 1 alone in the release path; all 17 sealed exams still catalogued')

for x in done: print('PASS', x)
print(f'{len(done)} checks passed')
