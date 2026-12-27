"""Batch 04 final corrections (GPT final audit C1-C3; C4 is checked by the kit check). Throwaway sandboxes and fakes only:
nothing trains, nothing is signalled, no other line is read."""
import atexit, hashlib, json, os, shutil, subprocess, sys, tempfile, types
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path[:0] = [str(E), str(REPO)]
import run_control as rc, curriculum_policy as cp
_tmp = []
def mktmp():
    d = tempfile.mkdtemp(prefix='zb-test-', dir='/tmp'); _tmp.append(d); return Path(d)
atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _tmp])
done = []
EXAM = 'z111/exam/sets/sbx-exam.json'; SECRET = 'staged-only exam question'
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
    s = t / 'staged.json'; s.write_text(json.dumps([['1b-solo', chr(0x4e00 + i), chr(0x4e00 + i)] for i in range(100)]))
    tool(t, 'release_curriculum.py', '--use', str(s), '--as', 'p1.json', '--exam', EXAM, check=True)
    return t
def tool(t, *a, check=False):
    r = subprocess.run([sys.executable, '-I', *a], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=180)
    if check: assert r.returncode == 0, (a, r.stdout, r.stderr)
    return r
def py(t, code):
    return subprocess.run([sys.executable, '-I', '-c', 'import sys;sys.path[:0]=[".","../.."]\n' + code], cwd=t / 'z111/engine',
                          capture_output=True, text=True, timeout=180)
def snap(t):
    return {p.relative_to(t).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in t.rglob('*')
            if p.is_file() and '__pycache__' not in p.parts and '.release' not in p.name and not p.name.endswith('.launch.log')}
BIND = 'import trainer_candidate as tc;tc.verify_release_integrity();tc.Trainer().bind_curriculum();print("BOUND")'
def staged(t, name='new.json', q=SECRET):
    p = t / name; p.write_text(json.dumps(dict(packet='n', items=[dict(prompt=q, answer='a', subject='s')]))); return p

# --- C1: a new exam while a Sleep waits is refused before any byte changes -------------------------------------------------
t = sandbox(); rd = t / 'runs/sbx'; rd.mkdir()
for k in (0, 25, 50, 75): (rd / f'joint-{k:05d}.json').write_text('{}')
(rd / 'presleep-00100.json').write_text(json.dumps(dict(kind='pre-sleep', step=100, parent='p')))
p = staged(t); before = snap(t)
r = tool(t, 'exam_catalog.py', 'add', str(p), '--as', 'set2-exam.json')
assert r.returncode != 0 and 'pre-Sleep pause is waiting at lesson 100' in r.stderr and SECRET not in r.stdout + r.stderr, r.stderr
assert snap(t) == before and not (t / 'z111/exam/sets/set2-exam.json').exists()
done.append('C1: adding an exam while a Sleep waits is refused under the lock; no byte changed, the exam text never printed')

# --- C1: staging rules and protected names --------------------------------------------------------------------------------
for k in (0, 25, 50, 75): (rd / f'joint-{k:05d}.json').unlink()
(rd / 'presleep-00100.json').unlink()
inside = t / 'z111/exam/stage-exam.json'; inside.write_bytes(p.read_bytes())
r = tool(t, 'exam_catalog.py', 'add', str(inside), '--as', 'set2-exam.json'); assert r.returncode != 0 and 'outside z111/exam' in r.stderr, r.stderr
inside.unlink()
r = tool(t, 'exam_catalog.py', 'add', 'z111/exam/sets/x-exam.json'); assert r.returncode != 0 and 'never adopted' in r.stderr, r.stderr
for bad in ('../x-exam.json', 'X-exam.json', 'sets/x-exam.json', 'x.json', 'sbx-exam.json'):
    r = tool(t, 'exam_catalog.py', 'add', str(p), '--as', bad); assert r.returncode != 0, bad
link = t / 'link.json'; link.symlink_to(p)
r = tool(t, 'exam_catalog.py', 'add', str(link), '--as', 'set2-exam.json'); assert r.returncode != 0 and 'symlink' in r.stderr
done.append('C1: a staged file inside the scanned folders, an in-place file, a symlink, bad or existing names are all refused')

# --- C1: the idle path: exam and catalog together, then a re-release locks the new catalog --------------------------------
assert 'BOUND' in py(t, BIND).stdout
r = tool(t, 'exam_catalog.py', 'add', str(p), '--as', 'set2-exam.json'); assert r.returncode == 0 and SECRET not in r.stdout, r.stdout + r.stderr
assert (t / 'z111/exam/sets/set2-exam.json').read_bytes() == p.read_bytes()
_, listed, _ = cp.load_catalog(t); assert 'z111/exam/sets/set2-exam.json' in listed and len(listed) == 2
r = py(t, BIND); assert 'catalog changed since the release' in r.stderr, r.stderr
assert tool(t, 'release_curriculum.py').returncode == 0 and 'BOUND' in py(t, BIND).stdout
done.append('C1: while stopped, the exam file and the catalog are published together; the trainer then waits for a re-release, which locks the new catalog')

# --- C1: an interrupted exam release is recovered (undone) before the next one -----------------------------------------
p2 = staged(t, 'new2.json', 'second staged question'); data = p2.read_bytes()
code = ('import release_journal as rj,exam_catalog as ec,json,hashlib\n'
        'cf="z111/exam/sealed-catalog.json";e=json.load(open("../../"+cf))["exams"]+[dict(file="z111/exam/sets/set3-exam.json",sha256=hashlib.sha256(open(%r,"rb").read()).hexdigest(),added="x",added_by="Zed")]\n'
        'files={"z111/exam/sets/set3-exam.json":open(%r,"rb").read(),cf:ec.catalog_bytes(e)}\n'
        'import pathlib\nwith rj.Lock(ec.E):\n'
        '  try:rj.publish(ec.E,ec.REPO,files,allowed=set(files),new_only={"z111/exam/sets/set3-exam.json"},_fault="swapping")\n'
        '  except rj.ReleaseError as x:print("FAULT",x)\n') % (str(p2), str(p2))
r = py(t, code); assert 'FAULT test fault at swapping' in r.stdout, r.stdout + r.stderr
assert rc and (t / 'z111/engine/.release-journal').exists()
p3 = staged(t, 'new3.json', 'third staged question')
r = tool(t, 'exam_catalog.py', 'add', str(p3), '--as', 'set4-exam.json'); assert r.returncode == 0 and 'recovered an interrupted release first' in r.stdout, r.stdout + r.stderr
assert not (t / 'z111/exam/sets/set3-exam.json').exists() and (t / 'z111/exam/sets/set4-exam.json').exists()
_, listed, _ = cp.load_catalog(t); assert sorted(listed) == ['z111/exam/sets/sbx-exam.json', 'z111/exam/sets/set2-exam.json', 'z111/exam/sets/set4-exam.json'], listed
done.append('C1: an exam release interrupted mid-swap is undone by the next add (journal recovery), and the catalog stays consistent')

# --- C2: the Sleep starts waiting between owner.py set's first check and its lock: refused under the lock ----------------
t2 = sandbox(); rd2 = t2 / 'runs/sbx'; rd2.mkdir()
for k in (0, 25, 50, 75): (rd2 / f'joint-{k:05d}.json').write_text('{}')
drv = t2 / 'race.py'
drv.write_text('''import sys, json, runpy
from pathlib import Path
E = Path(sys.argv[1]); RD = Path(sys.argv[2]); sys.path[:0] = [str(E), str(E.parents[1])]
import release_journal as rj
orig = rj.Lock.__enter__
def enter(self):
    (RD / "presleep-00100.json").write_text(json.dumps(dict(kind="pre-sleep", step=100, parent="p")))   # the trainer pauses NOW
    return orig(self)
rj.Lock.__enter__ = enter
sys.argv = [str(E / "owner.py"), "set", "reward_step_pct", "2"]
runpy.run_path(str(E / "owner.py"), run_name="__main__")
''')
before = (t2 / 'z111/engine/z111-settings.json').read_bytes(); man = (t2 / 'z111/engine/release-audit.json').read_bytes()
r = subprocess.run([sys.executable, '-I', str(drv), str(t2 / 'z111/engine'), str(rd2)], cwd=t2, capture_output=True, text=True, timeout=120)
assert r.returncode != 0 and 'paused before a Sleep' in r.stderr and (rd2 / 'presleep-00100.json').exists(), r.stdout + r.stderr
assert (t2 / 'z111/engine/z111-settings.json').read_bytes() == before and (t2 / 'z111/engine/release-audit.json').read_bytes() == man
done.append('C2: a Sleep that starts waiting between owner.py set\'s first check and its lock is caught under the lock; settings and manifest unchanged')

# --- C3: the started marker must name the exact process (pid + start time) or this launch (nonce) -------------------------
x = dict(run_id='sbx', pid=4242, pid_start='100', launch_nonce='n' * 32)
assert rc.started_matches(x, 'sbx', {4242: '100'}) and not rc.started_matches(x, 'sbx', {4242: '999'})       # reused PID
assert not rc.started_matches(x, 'other', {4242: '100'}) and not rc.started_matches(x, 'sbx', {}) and not rc.started_matches(None, 'sbx', {4242: '100'})
assert not rc.started_matches(dict(x, pid='4242'), 'sbx', {4242: '100'}) and not rc.started_matches(dict(x, pid_start=None), 'sbx', {4242: None})
assert rc.started_for_launch(x, 'sbx', 4242, 'n' * 32) and not rc.started_for_launch(x, 'sbx', 4242, 'm' * 32)
assert not rc.started_for_launch(x, 'sbx', 4243, 'n' * 32) and not rc.started_for_launch(dict(x, launch_nonce=None), 'sbx', 4242, None)
sys.path.insert(0, str(REPO / 'z111/app/pit')); import myzeddy_app as mz
fr = mktmp() / 'sbx'; fr.mkdir(); rc.write_atomic(fr / rc.STARTED, x)
prof = dict(run_dir=fr, folder='z111', cfg=dict(stop_at=25))
mz.pm = types.SimpleNamespace(scan=lambda *a: ({4242: '999'}, []))                                          # same PID, another process
assert mz.control_state(prof, [])['trainer_past_start_checks'] is False and mz.control_state(prof, [])['started'] is None
mz.pm = types.SimpleNamespace(scan=lambda *a: ({4242: '100'}, []))
assert mz.control_state(prof, [])['trainer_past_start_checks'] is True
o = (E / 'owner.py').read_text(); tr = (E / 'trainer_candidate.py').read_text()
assert o.count('rc.started_matches(x, R.name') == 2 and 'rc.started_for_launch(x, R.name, p.pid, nonce)' in o and 'ZEDDY_LAUNCH_NONCE=nonce' in o
assert 'launch_nonce=os.environ.get("ZEDDY_LAUNCH_NONCE")' in tr and "x.get('pid') == p.pid" not in o
done.append('C3: a marker counts only for the same run, PID and PID start time (a reused PID never does) or for this launch\'s nonce; owner.py start, status, start-watcher and the app all use those checks')

for d in done: print('PASS', d)
print(f'{len(done)} checks passed')
