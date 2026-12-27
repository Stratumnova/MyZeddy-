"""exam_admin.py: sealed set exam administration, verification and recovery (2026-12-27). Synthetic model fixtures only: saves
are written with the trainer's own save path and the step counter set by hand (no lesson, no optimizer step); the exam only
reads the model (inference). Nothing is launched or signalled; everything happens in a throwaway sandbox."""
import atexit, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path[:0] = [str(E), str(REPO)]
import curriculum_policy as cp
_tmp = []
def mktmp():
    d = tempfile.mkdtemp(prefix='zb-test-', dir='/tmp'); _tmp.append(d); return Path(d)
atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _tmp])
done = []
def tool(t, *a, check=False):
    r = subprocess.run([sys.executable, '-I', *a], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=600)
    if check: assert r.returncode == 0, (a, r.stdout, r.stderr)
    return r
HEAD = '''import sys,json;sys.path[:0]=[".","../.."]
import importlib.util
_s=importlib.util.spec_from_file_location("exam_admin","../exam/exam_admin.py");ea=importlib.util.module_from_spec(_s);_s.loader.exec_module(ea)
from pathlib import Path
R=Path("../..").resolve()
'''
def py(t, code):
    r = subprocess.run([sys.executable, '-I', '-c', HEAD + code], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=600)
    return r
def out(r):
    lines = [x for x in r.stdout.strip().splitlines() if x.startswith('{')]
    assert lines, r.stdout + r.stderr
    return json.loads(lines[-1])
def call(t, expr): return out(py(t, f'try:print(json.dumps({expr}))\nexcept ea.ExamRefused as e:print(json.dumps(dict(refused=str(e))))'))
SAVES = '''import trainer_candidate as tc,json
from pathlib import Path
root=Path(tc.RUN["run_dir"]);root.mkdir(parents=True,exist_ok=True)
import run_control as rc
t=tc.Trainer();t.bind_curriculum();p=t.save(root)
for s in STEPS:
    t.meta["step"]=s;t.meta["absolute_lesson_step"]=s;t.opt.step=s;t.meta["mailbox_report"]=dict(step=s)
    p=t.save(root,p)
print("SAVED",rc.joint_steps(root))
'''
def tree(*dirs):
    o = {}
    for d in dirs:
        for p in Path(d).rglob('*') if Path(d).exists() else []:
            if p.is_file() and not p.name.endswith('.lock') and not p.name.startswith('.release'): o[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return o
def canon(x): return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()

# --- fixture: a released 200-lesson plan with two sealed set exams, synthetic saves 0..200 --------------------------------
t = mktmp(); (t / 'z111').mkdir()
shutil.copytree(E, t / 'z111/engine', ignore=shutil.ignore_patterns('__pycache__', '.release*'))
shutil.copytree(REPO / 'src', t / 'src', ignore=shutil.ignore_patterns('__pycache__'))
(t / 'z111/curriculum/plans').mkdir(parents=True); shutil.copy(REPO / cp.ACCEPTED_FILE, t / cp.ACCEPTED_FILE)
(t / 'z111/exam/sets').mkdir(parents=True)
for f in ('exam_g1.py', 'exam_admin.py'): shutil.copy(REPO / 'z111/exam' / f, t / 'z111/exam' / f)
ITEMS = {'a': [dict(prompt=f'QPROMPT-A{i}', answer=f'ANSWER-A{i}', subject='sa1' if i < 3 else 'sa2') for i in range(6)],
         'b': [dict(prompt=f'QPROMPT-B{i}', answer=f'ANSWER-B{i}', subject='sb') for i in range(4)]}
EXA, EXB = 'z111/exam/sets/sbxa-exam.json', 'z111/exam/sets/sbxb-exam.json'
(t / EXA).write_text(json.dumps(dict(packet='sbx-a', items=ITEMS['a']))); (t / EXB).write_text(json.dumps(dict(packet='sbx-b', items=ITEMS['b'])))
tool(t, 'exam_catalog.py', 'init', check=True)
run = json.loads((E / 'r12-run.json').read_text())
run.update(run_id='sbx', run_dir=str(t / 'runs/sbx'), resource_name='sbx', lessons=0, stop_at=0, curriculum_file='', sets=[], g1_exams=[])
(t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2))
st = json.loads((E / 'z111-settings.json').read_text()); st.update(share_mode='owner', stop_share=0.5, space_share=0.25)
(t / 'z111/engine/z111-settings.json').write_text(json.dumps(st, indent=2) + '\n')
tool(t, 'make_release_audit.py', check=True); (t / 'runs').mkdir()
(t / 'staged.json').write_text(json.dumps([['1b-solo', chr(0x4e00 + i), chr(0x4e00 + i)] for i in range(200)]))
tool(t, 'release_curriculum.py', '--use', str(t / 'staged.json'), '--as', 'p1.json', '--exam', EXA, '--exam', EXB, check=True)
r = py(t, SAVES.replace('STEPS', repr(list(range(25, 225, 25))))); assert 'SAVED' in r.stdout, r.stdout + r.stderr
rd = t / 'runs/sbx'; ex = t / 'runs/sbx-exam'
RUN0 = tree(rd)
SECRET = [x[k] for v in ITEMS.values() for x in v for k in ('prompt', 'answer')]

# --- 1. identity, schedule as of the boundary, refusals; continuation refuses without evidence ---------------------------
i1 = call(t, 'ea.identity(R,100)'); i2 = call(t, 'ea.identity(R,200)')
assert [s['file'] for s in i1['schedule']] == [EXA] and [s['file'] for s in i2['schedule']] == [EXA, EXB], (i1, i2)
assert i1['step'] == 100 and len(i1['joint_sha']) == 64 and i1['run_id'] == 'sbx' and i1['seed'] == st['seed']
for expr, msg in (('ea.identity(R,50)', 'only at a Sleep save'), ('ea.identity(R,300)', 'nothing is scheduled'), ('ea.identity(R,0)', 'only at a Sleep save')):
    x = call(t, expr); assert msg in x.get('refused', ''), (expr, x)
keep = (t / EXB).read_bytes(); (t / EXB).write_bytes(keep + b' ')
x = call(t, 'ea.identity(R,200)'); assert 'changed' in x.get('refused', '') or 'digest' in x.get('refused', ''), x; (t / EXB).write_bytes(keep)
g = rd / 'governance-00100.json'; gk = g.read_bytes(); g.write_bytes(gk + b' ')
x = call(t, 'ea.identity(R,100)'); assert 'does not match its digest' in x.get('refused', ''), x; g.write_bytes(gk)
x = call(t, 'ea.verify(R,100)'); assert x['state'] == 'missing' and not x['ok'], x
r = py(t, 'import trainer_candidate as tc\ntry:tc.preflight(tc.RUN["run_dir"]);print("PASSED")\nexcept PermissionError as e:print("REFUSED",e)')
assert 'REFUSED the sealed exam of Sleep save 100' in r.stdout, r.stdout + r.stderr
done.append('identity verifies the committed Sleep save (chain and digests, seed, plan), the sealed catalog and the administrations scheduled as of that boundary (set1 at 100; set1+set2 at 200); off-boundary, unscheduled, a changed exam and a tampered save refuse; the trainer refuses to continue without published evidence')

# --- 2. administer: the existing metrics exactly, no raw item in any public report ----------------------------------------
REF = '''import trainer_candidate as tc
from completion_candidate import observe
g=ea._exam_g1(R); out={}
for step,files in ((100,[%r]),(200,[%r,%r])):
    m,_,_=tc.Trainer.load_neural(Path(tc.RUN["run_dir"])/f"neural-{step:05d}.npz"); E=m.edges()
    def forced(prompt, answer):                     # exam_g1.py at 025858c, verbatim
        a = list(answer.encode()) + [256]; h = {}; z = {}
        for b in prompt.encode(): h, z = m.tick(b, h, E)
        right = []
        for i, t in enumerate(a):
            right.append(max(range(257), key=lambda k: z.get(k, 0.)) == t)
            if i < len(a) - 1: h, z = m.tick(t, h, E)
        return right
    def examine(it):
        want = it["answer"].encode(); r = forced(it["prompt"], it["answer"])
        o = observe(m, it["prompt"].encode(), max(24, len(want) + 8))
        return o.raw == want and o.terminated, r, o.raw
    parts, body = g.administer(files, examine)
    out[step]=dict(step=step, weights=len(m.params), memory=sum(1 for k in m.params if k[0] == "r"), pass_line=g.PASS, body=body, **parts)
print(json.dumps(out))
''' % (EXA, EXA, EXB)
ref = out(py(t, REF))
x = call(t, 'ea.administer(R,100)'); assert x['ok'] and not x['already'] and x['state'] == 'committed', x
def report(step): return json.loads((ex / f'exam-g1-{step:05d}.json').read_text())
def compare(step):
    rep = report(step); want = ref[str(step)]; wrong = {k: {s: v.pop('wrong') for s, v in p.items()} for k, p in want['packets'].items()}
    for k in ('step', 'weights', 'memory', 'pass_line', 'packets', 'administrations', 'unique_exam_items', 'administered_items'):
        assert rep[k] == want[k], (step, k, rep[k], want[k])
    md = (ex / f'exam-g1-{step:05d}.md').read_text().splitlines()
    assert md[5:5 + len(want['body'])] == want['body'], (md, want['body'])
    priv = json.loads((ex / 'private' / f'exam-g1-{step:05d}.private.json').read_text()); assert priv['wrong'] == wrong
    pub = (ex / f'exam-g1-{step:05d}.json').read_bytes() + (ex / f'exam-g1-{step:05d}.md').read_bytes() + (ex / f'admin-{step:05d}.json').read_bytes()
    assert not [s for s in SECRET if s.encode() in pub], 'a sealed question or answer is in a public report'
    assert any(s.encode() in (ex / 'private' / f'exam-g1-{step:05d}.private.json').read_bytes() for s in SECRET)
    return rep
r100 = compare(100); B100 = {p.name: p.read_bytes() for p in (ex / 'exam-g1-00100.json', ex / 'exam-g1-00100.md', ex / 'private/exam-g1-00100.private.json')}
assert call(t, 'ea.verify(R,100)')['ok']
done.append('administer gives exactly the metrics of the 025858c exam (free/forced/first/stop per subject, administrations, counts, weights, memory, markdown body); the public JSON, markdown and marker hold no sealed question, answer or model output (private/ keeps the diagnostics)')

# --- 3. idempotent ---------------------------------------------------------------------------------------------------------
snap = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in ex.rglob('*') if p.is_file() and not p.name.endswith('.lock')}
for _ in range(2):
    x = call(t, 'ea.administer(R,100)'); assert x['ok'] and x['already'], x
assert {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in ex.rglob('*') if p.is_file() and not p.name.endswith('.lock')} == snap
done.append('a repeated administration (or recovery) of a committed, current result changes nothing: same bytes, same times')

# --- 4. interrupted before, during and after publication ------------------------------------------------------------------
for f_ in ('prepared', 'half', 'published'):
    r = py(t, f'try:ea.administer(R,200,_fault="{f_}")\nexcept RuntimeError as e:print("FAULT",e)'); assert f'FAULT test fault at {f_}' in r.stdout, r.stdout + r.stderr
    x = call(t, 'ea.verify(R,200)'); assert x['state'] == 'partial' and not x['ok'], x
    x = call(t, 'dict(p=ea.evidence_problem(R))'); assert 'Sleep save 200' in x['p'] and 'partial' in x['p'], x
x = call(t, 'ea.recover(R)'); assert x['ok'] and [y['already'] for y in x['results']] == [True, False], x
compare(200); assert call(t, 'ea.verify(R,200)')['ok']
br = sorted(p.name for p in (ex / 'broken').iterdir()); assert br == ['00200-1', '00200-2', '00200-3'], br
assert json.loads((ex / 'broken/00200-1/admin-00200.json').read_text())['state'] == 'prepared'
B200 = (ex / 'exam-g1-00200.json').read_bytes()
done.append('an administration interrupted after its prepared marker, between report files, or after all files but before commit is never counted (partial; the trainer refuses); recover republishes with the same metrics and keeps every leftover in broken/')

# --- 5. tampered, damaged and missing reports or markers ------------------------------------------------------------------
cases = [('exam-g1-00100.json', lambda b: b.replace(b'"free": ', b'"free":  ', 1)), ('exam-g1-00100.md', lambda b: b + b'\n'),
         ('admin-00100.json', lambda b: b.replace(b'"seed": ', b'"seed": 1', 1)), ('private/exam-g1-00100.private.json', None)]
for k, (name, edit) in enumerate(cases, 1):
    p = ex / name; orig = p.read_bytes()
    if edit: p.write_bytes(edit(orig))
    else: p.unlink()
    x = call(t, 'ea.verify(R,100)'); assert x['state'] == 'broken' and not x['ok'], (name, x)
    r = py(t, 'import trainer_candidate as tc\ntry:tc.preflight(tc.RUN["run_dir"]);print("PASSED")\nexcept PermissionError as e:print("REFUSED",e)')
    assert 'REFUSED the sealed exam of Sleep save 100' in r.stdout and 'broken' in r.stdout, r.stdout + r.stderr
    x = call(t, 'ea.recover(R)'); assert x['ok'] and not x['results'][0]['already'], x
    for n_, b_ in B100.items(): assert (ex / ('private/' if 'private' in n_ else '') / n_).read_bytes() == b_, n_
    kept = ex / 'broken' / f'00100-{k}' / Path(name).name
    assert (kept.read_bytes() == edit(orig)) if edit else not kept.exists(), name
done.append('a tampered report, markdown or marker, or a missing private file, makes the result broken (trainer refuses); recover moves the damaged files to broken/ (never deleted) and republishes byte-identical reports')

# --- 6. stale: a self-consistent result for another identity is refused, never overwritten --------------------------------
mk = json.loads((ex / 'admin-00100.json').read_text()); rep = report(100); keepb = {n: (ex / n).read_bytes() for n in ('admin-00100.json', 'exam-g1-00100.json')}
mk['identity']['joint_sha'] = '0' * 64; mk['identity_sha256'] = hashlib.sha256(canon(mk['identity'])).hexdigest()
rep['identity'] = mk['identity']; rep['identity_sha256'] = mk['identity_sha256']; jb = json.dumps(rep, ensure_ascii=False, indent=1).encode()
(ex / 'exam-g1-00100.json').write_bytes(jb); mk['files']['json'] = hashlib.sha256(jb).hexdigest(); (ex / 'admin-00100.json').write_text(json.dumps(mk, indent=1) + '\n')
s0 = tree(ex); x = call(t, 'ea.verify(R,100)'); assert x['state'] == 'stale', x
x = call(t, 'ea.administer(R,100)'); assert 'kept unchanged' in x.get('refused', ''), x
assert tree(ex) == s0
for n, b in keepb.items(): (ex / n).write_bytes(b)
assert call(t, 'ea.verify(R,100)')['ok']
done.append('a committed, self-consistent result for another identity of the boundary is stale: refused and left byte for byte, never overwritten')

# --- 7. locks ---------------------------------------------------------------------------------------------------------------
(ex / 'exam-g1-00100.md').write_bytes(B100['exam-g1-00100.md'] + b'x')
for code_, msg in (('import fcntl,sys,time;f=open(sys.argv[1],"a");fcntl.flock(f,fcntl.LOCK_EX);print("HELD",flush=True);time.sleep(30)', 'another exam administration'),
                   ('import sys,time;sys.path.insert(0,sys.argv[2]);import release_journal as rj;l=rj.Lock(sys.argv[2]).__enter__();print("HELD",flush=True);time.sleep(30)', 'release lock')):
    h = subprocess.Popen([sys.executable, '-I', '-c', code_, str(ex / '.admin.lock'), str(t / 'z111/engine')], stdout=subprocess.PIPE, text=True)
    assert h.stdout.readline().strip() == 'HELD'
    s0 = tree(ex); x = call(t, 'ea.administer(R,100)'); h.kill(); h.wait()
    assert msg in x.get('refused', ''), (msg, x); assert tree(ex) == s0
x = call(t, 'ea.recover(R)'); assert x['ok'] and call(t, 'ea.verify(R,100)')['ok']
done.append('one administration at a time (its own lock) and never during a release, rollback or settings change (release lock): both refuse with nothing changed')

# --- 8. CLIs, the app's file pattern, the trainer continues ---------------------------------------------------------------
r = tool(t, '../exam/exam_admin.py', 'verify', '200'); assert r.returncode == 0 and json.loads(r.stdout)['ok'], r.stdout + r.stderr
r = tool(t, '../exam/exam_admin.py', 'evidence'); assert r.returncode == 0 and json.loads(r.stdout)['problem'] is None, r.stdout
r = tool(t, '../exam/exam_g1.py', '200'); assert r.returncode == 0 and 'set exam at lesson 200' in r.stdout and not [s for s in SECRET if s in r.stdout], r.stdout + r.stderr
assert (ex / 'exam-g1-00200.json').read_bytes() == B200
for f in ex.glob('exam-*.json'): int(f.stem.split('-')[-1])   # the MyZeddy app sorts exam-*.json by this; every name still parses
r = py(t, 'import trainer_candidate as tc\ntc.preflight(tc.RUN["run_dir"]);print("PASSED")'); assert 'PASSED' in r.stdout, r.stdout + r.stderr
done.append('exam_admin.py verify/evidence and exam_g1.py STEP (now through exam_admin, idempotent, no raw items printed) work; every exam-*.json name still parses for the app; with all evidence published the trainer preflight passes')

# --- 9. a rollback archives the later branch's results ---------------------------------------------------------------------
x = out(tool(t, 'rollback.py', 'plan', '150')); moved = sorted(m['rel'] for m in x['plan']['moves'] if m['area'] == 'exam')
assert moved == sorted(['admin-00200.json', 'exam-g1-00200.json', 'exam-g1-00200.md', 'private/exam-g1-00200.private.json']
                       + [f'broken/00200-{k}/{n}' for k in (1, 2, 3) for n in os.listdir(ex / f'broken/00200-{k}')]), moved
x = out(tool(t, 'rollback.py', 'apply', '150', '--approval', x['digest'])); assert x['ok'], x
assert not (ex / 'admin-00200.json').exists() and call(t, 'ea.verify(R,100)')['ok'] and call(t, 'dict(p=ea.evidence_problem(R))')['p'] is None
done.append('a rollback to 150 archives save 200\'s marker, reports, private diagnostics and broken leftovers; save 100\'s evidence stays valid')

# --- 10. nothing trained, nothing launched --------------------------------------------------------------------------------
now_ = tree(rd); assert {k: v for k, v in now_.items() if not Path(k).name.startswith(('joint-00175', 'joint-00200', 'neural-00175', 'neural-00200', 'governance-00175', 'governance-00200', 'rollback-history'))} == \
    {k: v for k, v in RUN0.items() if not Path(k).name.startswith(('joint-00175', 'joint-00200', 'neural-00175', 'neural-00200', 'governance-00175', 'governance-00200'))}
x = call(t, 'dict(s=[__import__("rollback").save_meta(Path(__import__("trainer_candidate").RUN["run_dir"]),s)["step"] for s in (0,100,150)])'); assert x['s'] == [0, 100, 150], x
import proc_match as pm
assert pm.scan(t, 'z111/engine/r12_launch.py', 'python') == ({}, []), 'something was launched'
src = (REPO / 'z111/exam/exam_admin.py').read_text()
for bad in ('import subprocess', 'subprocess.', 'os.system', 'os.kill', 'signal.', 'unlink(', 'rmtree', 'os.remove', '.train(', 'opt.step'):
    assert bad not in src, bad
done.append('no model, checkpoint, plan or exam byte changed by any administration (the run folder is as the fixture wrote it, apart from the rollback); exam_admin.py has no subprocess, signal, delete or training call')

for d in done: print('PASS', d)
print(f'{len(done)} checks passed')
