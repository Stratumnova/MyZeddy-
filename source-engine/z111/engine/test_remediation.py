"""Batch 01 remediation R1-R7 (Zeddybase, approved by Zed 2026-12-26). Every case runs in a throwaway sandbox copy, a fake
/proc tree or an in-process journal. No model is trained, no real process is signalled, nothing outside /tmp is written."""
import atexit, fcntl, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path.insert(0, str(E))
import curriculum_policy as cp, release_journal as rj, proc_match as pm
_tmp = []
def mktmp():
    d = tempfile.mkdtemp(prefix='zb-test-', dir='/tmp'); _tmp.append(d); return Path(d)
atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _tmp])
done = []
EXAM = 'z111/exam/sets/sbx-exam.json'; SECRET = 'sbx-only exam question'

def sandbox(rows, settings=None, exams=1):
    t = mktmp(); (t / 'z111').mkdir()
    shutil.copytree(E, t / 'z111/engine', ignore=shutil.ignore_patterns('__pycache__', '.release*'))
    shutil.copytree(REPO / 'src', t / 'src', ignore=shutil.ignore_patterns('__pycache__'))
    (t / 'z111/curriculum/plans').mkdir(parents=True); shutil.copy(REPO / cp.ACCEPTED_FILE, t / cp.ACCEPTED_FILE)
    (t / 'z111/curriculum/sets').mkdir(); (t / 'z111/curriculum/sets/set1.json').write_text(json.dumps(rows))
    (t / 'z111/exam/sets').mkdir(parents=True); shutil.copy(REPO / 'z111/exam/exam_g1.py', t / 'z111/exam/exam_g1.py'); shutil.copy(REPO / 'z111/exam/exam_admin.py', t / 'z111/exam/exam_admin.py')
    (t / EXAM).write_text(json.dumps(dict(packet='sbx', items=[dict(prompt=SECRET, answer='x', subject='s')])))
    tool(t, 'exam_catalog.py', 'init', check=True)
    run = json.loads((E / 'r12-run.json').read_text())
    run.update(run_id='sbx', run_dir=str(t / 'runs/sbx'), resource_name='sbx', lessons=0, stop_at=0, curriculum_file='', sets=[], g1_exams=[])
    (t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2))
    st = json.loads((E / 'z111-settings.json').read_text()); st.update(settings or dict(share_mode='owner', stop_share=0.5, space_share=0.25))
    (t / 'z111/engine/z111-settings.json').write_text(json.dumps(st, indent=2) + '\n')
    tool(t, 'make_release_audit.py', check=True); (t / 'runs').mkdir()
    return t
def tool(t, *a, check=False):
    r = subprocess.run([sys.executable, '-I', *a], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=180)
    if check: assert r.returncode == 0, (a, r.stdout, r.stderr)
    return r
def py(t, code):
    return subprocess.run([sys.executable, '-I', '-c', 'import sys;sys.path[:0]=[".","../.."]\n' + code], cwd=t / 'z111/engine',
                          capture_output=True, text=True, timeout=180)
def snapshot(t): return {p.relative_to(t).as_posix(): p.read_bytes() for p in (t / 'z111').rglob('*') if p.is_file() and '.release' not in p.name and '__pycache__' not in p.parts}
def attach(t, rows, name='p1.json', exams=()):
    s = t / 'staged.json'; s.write_text(json.dumps(rows))
    return tool(t, 'release_curriculum.py', '--use', str(s), '--as', name, *[x for e in exams for x in ('--exam', e)])
copy = lambda n, off=0: [['1b-solo', chr(0x4e00 + off + i), chr(0x4e00 + off + i)] for i in range(n)]
BIND = 'import trainer_candidate as tc;tc.verify_release_integrity();print(len(tc.Trainer().bind_curriculum()),"BOUND")'

# --- R1: settings published between import and lock -> launch refuses before creating anything ----------------------------
t = sandbox(copy(25)); assert attach(t, copy(25)).returncode == 0
code = '''import json,release_journal as rj,make_release_audit as mra
import trainer_candidate as tc                       # loads stop 0.5 (as an imported module would)
st=json.loads(open("z111-settings.json").read());st["stop_share"]=0.123
files={"z111/engine/z111-settings.json":(json.dumps(st,indent=2)+"\\n").encode()};files[mra.MANIFEST]=mra.manifest_bytes(overrides=files)
with rj.Lock(mra.E):rj.publish(mra.E,mra.REPO,files)  # a release slips in before the trainer takes its lock
tc.verify_release_integrity();print("DISK-VERIFIED")    # the old check alone passes (GPT's reproduction)
try:tc.launch(tc.RUN["run_dir"],tc.RELEASE)
except PermissionError as e:print("REFUSED",e)
import os;print("RUNDIR",os.path.exists(tc.RUN["run_dir"]))'''
r = py(t, code); assert 'DISK-VERIFIED' in r.stdout and 'REFUSED settings changed after' in r.stdout and 'RUNDIR False' in r.stdout, r.stdout + r.stderr
with rj.Lock(t / 'z111/engine'):                       # r12_launch takes the lock BEFORE importing: refused while a release holds it
    r = tool(t, 'r12_launch.py', 'launch'); assert r.returncode != 0 and 'launch refused' in r.stderr and not (t / 'runs/sbx').exists(), r.stderr
src = (E / 'r12_launch.py').read_text(); assert src.index('release_journal.Lock(E,shared=True)') < src.index('import trainer_candidate')
done.append('R1: release between import and lock refused at launch (disk check alone passed); r12_launch locks before importing')

# --- R2: protected destinations, new files only, symlinks ----------------------------------------------------------------
t = sandbox(copy(25)); before = snapshot(t)
for name in ('../exam/sets/sbx-exam.json', 'z111/exam/sets/sbx-exam.json', 'z111/curriculum/accepted-answers.json', 'z111/curriculum/sets/set1.json',
             'z111/engine/r12-run.json', '/tmp/x.json', 'plan.txt', '.hidden.json', 'a/b.json'):
    r = attach(t, copy(25), name); assert r.returncode != 0 and 'plan name' in r.stderr, (name, r.stderr)
assert snapshot(t) == before
assert attach(t, copy(25), 'first.json').returncode == 0
t2 = sandbox(copy(25)); (t2 / 'z111/curriculum/plans/first.json').write_text('[]'); b2 = snapshot(t2)
r = attach(t2, copy(25), 'first.json'); assert r.returncode != 0 and 'already exists' in r.stderr and snapshot(t2) == b2, r.stderr
t3 = sandbox(copy(25)); shutil.rmtree(t3 / 'z111/curriculum/plans'); os.symlink(t3 / 'z111/exam/sets', t3 / 'z111/curriculum/plans')
r = attach(t3, copy(25), 'sbx-exam.json'); assert r.returncode != 0 and 'symlink' in r.stderr, r.stderr
code = '''import release_curriculum as rc
for f in ("z111/exam/sets/sbx-exam.json","z111/curriculum/accepted-answers.json","z111/curriculum/sets/set1.json"):
    try:rc.publish({f:b"[]"},{f});print("WROTE",f)
    except rc.Refused as e:print("REFUSED-BUILD",f)
    except Exception as e:print("REFUSED-PUBLISH",f,type(e).__name__)
import release_journal as rj
try:
    with rj.Lock(rc.E):rj.publish(rc.E,rc.REPO,{"z111/exam/sets/sbx-exam.json":b"[]"},allowed={"z111/engine/r12-run.json"})
except rj.ReleaseError as e:print("JOURNAL-REFUSED")'''
b4 = snapshot(t); r = py(t, code)
assert 'WROTE' not in r.stdout and r.stdout.count('REFUSED-BUILD') == 3 and 'JOURNAL-REFUSED' in r.stdout and snapshot(t) == b4, r.stdout + r.stderr
done.append('R2: exam, accepted list, lesson set, engine file, absolute, relative-escape and bad names refused; existing plan and symlinked folder refused; publish allow-list refuses')

# --- R3: sealed catalog: every set names an exam, all exams checked, changes and strays refused ------------------------
t = sandbox(copy(100))
r = attach(t, copy(100)); assert r.returncode != 0 and 'needs its sealed exam' in r.stderr, r.stderr
r = attach(t, copy(100), exams=['z111/exam/sets/not-there-exam.json']); assert r.returncode != 0 and 'not in the sealed catalog' in r.stderr, r.stderr
r = attach(t, copy(100), exams=[EXAM, EXAM]); assert r.returncode != 0 and 'no completed set needs' in r.stderr, r.stderr
r = attach(t, copy(99) + [['cmd1', SECRET, 'ok']], exams=[EXAM]); assert r.returncode != 0 and 'sealed exam question' in r.stderr and SECRET not in r.stderr, r.stderr
assert attach(t, copy(100), exams=[EXAM]).returncode == 0
run = json.loads((t / 'z111/engine/r12-run.json').read_text())
assert run['sets'] == [dict(set='set1', start=1, end=100, exam=EXAM)] and run['g1_exams'] == [EXAM] and run['sealed_catalog_sha256']
assert 'BOUND' in py(t, BIND).stdout
(t / 'z111/exam/sets/stray-exam.json').write_text(json.dumps(dict(items=[dict(prompt='p', answer='a')])))   # an uncatalogued exam file
r = py(t, BIND); assert 'not in the catalog' in r.stderr, r.stderr; (t / 'z111/exam/sets/stray-exam.json').unlink()
keep = (t / EXAM).read_bytes(); (t / EXAM).write_bytes(keep.replace(b'"x"', b'"y"'))                     # a catalogued exam changed
r = py(t, BIND); assert 'catalogued sealed exam changed' in r.stderr, r.stderr
r = tool(t, 'release_curriculum.py'); assert r.returncode != 0 and 'changed' in r.stderr, r.stderr
(t / EXAM).write_bytes(keep); assert 'BOUND' in py(t, BIND).stdout
(t / 'set2-staged.json').write_text(json.dumps(dict(packet='s2', items=[dict(prompt='next set q', answer='a', subject='s')])))
tool(t, 'exam_catalog.py', 'add', str(t / 'set2-staged.json'), '--as', 'set2-exam.json', check=True)    # owner adds an exam (Batch 04 C1: staged outside)
r = py(t, BIND); assert 'catalog changed since the release' in r.stderr, r.stderr
r = py(t, 'import sys;sys.argv=["exam_g1.py","100"];import runpy;runpy.run_path("../exam/exam_g1.py",run_name="__main__")')
assert 'exam refused' in (r.stderr + r.stdout), r.stderr                                                # exams refuse too
assert tool(t, 'release_curriculum.py').returncode == 0 and 'BOUND' in py(t, BIND).stdout              # re-release locks the new catalog
acc = t / cp.ACCEPTED_FILE; acc.write_text(json.dumps(dict(entries=[dict(skill='cmd1', question='next set q', answer='z', added_by='Zed')])))
r = tool(t, 'release_curriculum.py'); assert r.returncode != 0 and 'sealed exam question' in r.stderr, r.stderr   # accepted list vs ALL exams
done.append('R3: completed set without exam, unlisted exam, extra exam, lesson on an unscheduled exam question refused; stray or changed exam blocks bind and release; added exam needs a re-release; exam_g1 refuses; accepted answers checked against all exams')

# --- R4: pack size and set length before publication ----------------------------------------------------------------
for n, ok in ((1, 0), (24, 0), (25, 1), (100, 1), (101, 0)):
    t = sandbox(copy(25)); before = snapshot(t)
    r = attach(t, copy(n), exams=[EXAM] if n >= 100 else [])
    assert (r.returncode == 0) == bool(ok), (n, r.stderr)
    if not ok: assert 'multiple of 25' in r.stderr and snapshot(t) == before, (n, r.stderr)
t = sandbox(copy(25), settings=dict(share_mode='owner', stop_share=0.5, space_share=0.25, set_length=99)); before = snapshot(t)
r = attach(t, copy(25)); assert r.returncode != 0 and 'set_length' in r.stderr and snapshot(t) == before, r.stderr
done.append('R4: 1, 24, 101 refused before anything is written; 25 and 100 released; set_length 99 refused')

# --- R5: owner settings under the lock, settings + manifest as one journal entry ----------------------------------------
t = sandbox(copy(25)); assert attach(t, copy(25)).returncode == 0
def owner(t, *a): return subprocess.run([sys.executable, '-I', 'z111/engine/owner.py', *a], cwd=t, capture_output=True, text=True, timeout=120)
r = owner(t, 'set', 'stop_share', '0.4'); assert r.returncode == 0, r.stderr
assert json.loads((t / 'z111/engine/z111-settings.json').read_text())['stop_share'] == 0.4 and 'BOUND' in py(t, BIND).stdout
assert not rj.pending(t / 'z111/engine')
before = snapshot(t)
with rj.Lock(t / 'z111/engine', shared=True):                                    # as a running trainer would hold it
    r = owner(t, 'set', 'stop_share', '0.3'); assert r.returncode != 0 and 'release lock' in r.stderr, r.stderr
    r = owner(t, 'watch', 'add', 'd:1:2'); assert r.returncode != 0 and 'release lock' in r.stderr, r.stderr
assert snapshot(t) == before
ws = (REPO / 'z111/app/pit/workshop.py').read_text()
assert ws.count("Engine-tab writes are switched off in Zeddybase until Batch 02") == 2
done.append('R5: owner set publishes settings + manifest together (still verifies); refused with no change while the lock is held; Workshop engine writes switched off')

# --- R6: process matching on a fake /proc; own mailbox -------------------------------------------------------------------
P = mktmp(); repo = mktmp(); other = mktmp(); (repo / 'z111/engine').mkdir(parents=True); (repo / 'z111/engine/r12_launch.py').write_text('')
W = 'z111/engine/r12_launch.py'
def fake(pid, argv, cwd=None, start='111'):
    d = P / str(pid); d.mkdir(); (d / 'cmdline').write_bytes(b'\0'.join(a.encode() for a in argv) + b'\0')
    (d / 'stat').write_text(f'{pid} (python3) S ' + ' '.join(['0'] * 18 + [start, '0']) + '\n')
    if cwd is not None: os.symlink(cwd, d / 'cwd')
fake(101, ['python3', '-I', W, 'launch'], repo)                                    # the real trainer
fake(102, ['python3', '-I', W, 'launch'], other)                                   # another repo's trainer (S28)
fake(103, ['python3', '-I', W, 'launch'])                                          # folder unreadable
fake(104, ['/usr/bin/python3', '-u', str(repo / W), 'launch'], other)               # absolute path to this repo's file
fake(105, ['python3', '-I', '-c', 'import time', W, 'launch'], repo)                # a -c decoy
fake(106, ['python3', '-X', 'dev', W, 'launch'], repo)                              # value flag before the script
fake(107, ['bash', W], repo)                                                       # wrong interpreter kind
fake(108, ['python3', 'other.py', W], repo)                                        # the name only as a later argument
fake(109, ['python3', W], '/data/local/pit/rootfs' + str(repo))                     # Android view of the Pit path
c, a = pm.scan(repo, W, 'python', proc=P)
assert sorted(c) == [101, 104, 106, 109] and a == [103], (c, a)
assert pm.still_same(repo, W, 'python', 101, c[101], proc=P)
(P / '101/stat').write_text('101 (python3) S ' + ' '.join(['0'] * 18 + ['999', '0']) + '\n')                 # PID reused
assert not pm.still_same(repo, W, 'python', 101, c[101], proc=P)
assert pm.script_arg(['bash', '-c', 'x', W], 'bash') is None and pm.script_arg(['bash', 'z111/exam/exam_watch.sh'], 'bash') == 'z111/exam/exam_watch.sh'
own = (REPO / 'z111/engine/owner.py').read_text()
assert 'pm.still_same(REPO, TRAINER' in own and "os.kill(p, signal.SIGTERM) for p in ps" not in own
t = sandbox(copy(25)); assert attach(t, copy(25)).returncode == 0
r = py(t, 'import trainer_candidate as tc;tc.mailbox_dir().mkdir();tc.report_mailbox({"weights":1});print(sorted(p.name for p in tc.mailbox_dir().iterdir()), tc.mailbox_dir())')
assert "['ab_live_report.md']" in r.stdout and str(t / 'runs/sbx-mailbox') in r.stdout, r.stdout + r.stderr
done.append('R6: confirmed / ambiguous / no-match on a fake /proc (decoys, other repo, unreadable folder, value flags, Android path); PID reuse caught before a signal; per-run mailbox')

# --- R7: recovery validates everything first; interrupted cleanup; bad journals ------------------------------------------
def jrepo():
    t = mktmp(); (t / 'z111/engine').mkdir(parents=True)
    for k in 'abc': (t / f'z111/engine/{k}.json').write_bytes(f'OLD-{k}'.encode())
    return t, t / 'z111/engine'
NEW = {f'z111/engine/{k}.json': f'NEW-{k}'.encode() for k in 'abc'}
def files(t): return {k: (t / k).read_bytes() for k in NEW}
t, eng = jrepo()
with rj.Lock(eng):
    try: rj.publish(eng, t, NEW, _fault='swapped')
    except rj.ReleaseError: pass
    (rj.journal_dir(eng) / 'old/2').write_bytes(b'DAMAGED')                        # the LAST backup is damaged
    mid = files(t)
    try: rj.recover(eng, t); raise AssertionError('recovered with a damaged copy')
    except rj.ReleaseError as e: assert 'no file was changed' in str(e)
    assert files(t) == mid and rj.pending(eng)                                      # nothing was touched
t, eng = jrepo()
with rj.Lock(eng):
    try: rj.publish(eng, t, NEW, _fault='cleanup')
    except rj.ReleaseError: pass
    assert not rj.pending(eng) and (eng / rj.TOMB_NAME).exists()
    assert 'interrupted cleanup' in rj.recover(eng, t) and not (eng / rj.TOMB_NAME).exists() and files(t) == NEW
t, eng = jrepo()
with rj.Lock(eng):
    try: rj.publish(eng, t, NEW, _fault='committed')
    except rj.ReleaseError: pass
    shutil.rmtree(rj.journal_dir(eng) / 'new')                                       # copies lost, but every target is already complete
    assert 'complete' in rj.recover(eng, t) and files(t) == NEW and not rj.pending(eng)
for bad in (dict(state='weird'), dict(path='../outside.json'), dict(path='/etc/passwd')):
    t, eng = jrepo()
    with rj.Lock(eng):
        try: rj.publish(eng, t, NEW, _fault='prepared')
        except rj.ReleaseError: pass
        jf = rj.journal_dir(eng) / 'journal.json'; j = json.loads(jf.read_text())
        if 'state' in bad: j['state'] = bad['state']
        else: j['files'][0]['path'] = bad['path']
        jf.write_text(json.dumps(j)); mid = files(t)
        try: rj.recover(eng, t); raise AssertionError(bad)
        except rj.ReleaseError: pass
        assert files(t) == mid and rj.pending(eng)
done.append('R7: damaged later copy refused with nothing changed; interrupted cleanup finished; lost copies with complete targets cleaned; unknown state and outside paths refused untouched')
print('PASS Batch 01 remediation:', len(done), 'groups'); [print('  ', d) for d in done]
