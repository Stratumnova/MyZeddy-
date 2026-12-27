"""Release safety (Zeddybase Batch 01: E01, E02, E06, E07, E08). Validator rules, the recoverable journal at every failure
step, the real release_curriculum.py / continue_pack.py in throwaway sandboxes, and the trainer's startup refusals.
Uses Zeddybase's own curriculum copies and made-up exams only. Trains nothing; never touches this repo's run or settings."""
import fcntl, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path.insert(0, str(E))
import curriculum_policy as cp, release_journal as rj
import atexit
done = []
_tmp = []
def mktmp():
    d = tempfile.mkdtemp(prefix='zb-test-', dir='/tmp'); _tmp.append(d); return d
atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _tmp])

def refused(rows, repo=REPO, exams=(), has=None):
    try: cp.validate(rows, repo, list(exams)); return None
    except cp.CurriculumError as e:
        if has: assert has in str(e), str(e)
        return str(e)

# --- 1. rows, copy kinds, count kinds ------------------------------------------------------------------------------
assert refused([['1b-solo', 'a', '']], has='three non-empty') and refused([['', 'a', 'a']], has='three non-empty')
assert refused([['1b-solo', 'a']], has='three non-empty') and refused([['1b-solo', 'a', 7]], has='three non-empty')
assert refused([['1b-solo', 'A', 'B']], has='copy lesson') and refused([['stranger-3b', '蔁', '蔀']], has='copy lesson')
assert refused([['1b-solo', 'e\u0301', '\u00e9']], has='copy lesson')          # decomposed vs composed e-acute: exact bytes, no normalising
assert not refused([['1b2b-mark', '¢,<', '¢'], ['1b-solo', 'A', 'A'], ['cmd1', 'Zed, tu', 'rn.']])   # exact kind names, not prefixes
for q, a, ok in (('Zed, 4', '5.', 1), ('Zed, 9', '10.', 1), ('Zed, 4', '5', 0), ('Zed, 4', 'five.', 0), ('Zed,4', '5.', 0), ('Zed, 45', '6.', 0)):
    assert (refused([['count-next', q, a]]) is None) == bool(ok), (q, a)
for q, a, ok in (('Zed, 45', '6.', 1), ('Boss, 89', '10.', 1), ('Demon, 01', '2.', 1), ('Zed, 45', '46.', 0), ('Zed, 47', '8.', 0), ('Zed, 4', '5.', 0)):
    assert (refused([['count-next-2', q, a]]) is None) == bool(ok), (q, a)
for q, a, ok in (('Demon, 567', '8.', 1), ('Demon, 789', '10.', 1), ('Demon, 567', '568.', 0), ('Demon, 568', '9.', 0)):
    assert (refused([['count-next-3', q, a]]) is None) == bool(ok), (q, a)
counts = 0
for f in sorted(list((REPO / 'z111/curriculum/sets').rglob('*.json')) + list((REPO / 'archive/s26-s28-materials/sets').rglob('*.json'))):  # Batch 04: Set 1 + the archived sets
    rows = json.loads(f.read_text())
    if not isinstance(rows, list): continue
    counts += sum(1 for r in rows if r[0] in cp.COUNT_KINDS)
    assert refused(rows) is None, (f.name, refused(rows))                     # every set Zeddybase carries passes as written
assert counts == 150, counts
done.append('rows/copy/count: all Zeddybase lesson sets pass, 150 counting lessons by the last-digit rule')

# --- 2. repeats, alternates, accepted answers, exam overlap ---------------------------------------------------------
assert not refused([['1b-solo', 'a', 'a']] * 3 + [['cmd1', 'Zed, tu', 'rn.']] * 2)          # identical repeats: allowed
assert refused([['cmd1', '1+1', '2'], ['cmd1', '1+1', 'two']], has='accepted-answers.json')
def repo_with(entries=(), exams=None):
    t = Path(mktmp()); (t / 'z111/curriculum').mkdir(parents=True); (t / 'z111/exam/sets').mkdir(parents=True)
    (t / cp.ACCEPTED_FILE).write_text(json.dumps(dict(entries=list(entries))))
    cat = []
    for name, qs in (exams or {}).items():
        b = json.dumps(dict(items=[dict(prompt=q, answer='x', subject='s') for q in qs])).encode(); (t / f'z111/exam/sets/{name}').write_bytes(b)
        cat.append(dict(file=f'z111/exam/sets/{name}', sha256=__import__('hashlib').sha256(b).hexdigest()))
    (t / cp.CATALOG_FILE).write_text(json.dumps(dict(exams=cat)))
    return t
Z = lambda s, q, a, by='Zed': dict(skill=s, question=q, answer=a, added_by=by)
t = repo_with([Z('cmd1', '1+1', '2'), Z('cmd1', '1+1', 'two')])
assert not refused([['cmd1', '1+1', '2'], ['cmd1', '1+1', 'two'], ['cmd1', '1+1', '2']], t)
assert refused([['cmd1', '1+1', '2'], ['cmd1', '1+1', 'two'], ['cmd1', '1+1', '3']], t, has='accepted-answers.json')  # 3 is not listed
assert cp.validate([['cmd1', '1+1', '2'], ['cmd1', '1+1', 'two']], t, [])['accepted_alternates'] == 1
t2 = repo_with([Z('cmd1', 'A', 'B'), Z('cmd1', 'A', 'A')])                      # relabelling a copy question cannot pass
assert refused([['1b-solo', 'A', 'A'], ['cmd1', 'A', 'B']], t2, has='built-in check')
for bad, why in (([Z('1b-solo', 'A', 'B')], 'built-in check'), ([Z('cmd1', 'q', 'a', by='GPT')], 'only Zed'), ([dict(skill='cmd1')], 'needs')):
    assert refused([['cmd1', 'x', 'y']], repo_with(bad), has=why)
SECRET = 'exam-only question 7'
t3 = repo_with(exams={'a-exam.json': ['other'], 'b-exam.json': [SECRET]})
msg = refused([['cmd1', 'fine', 'ok'], ['cmd1', SECRET, 'ok']], t3, ['z111/exam/sets/a-exam.json'])     # b is catalogued, not scheduled
assert msg and '1 lesson' in msg and 'all 2 catalogued' in msg and SECRET not in msg, msg              # every catalogued exam; no exam text
assert not refused([['cmd1', 'fine', SECRET]], t3, ['z111/exam/sets/b-exam.json'])                       # answers may overlap
assert refused([['cmd1', 'x', 'y']], repo_with([Z('cmd1', SECRET, 'y')], exams={'b-exam.json': [SECRET]}), [], has='sealed exam question')
assert refused([['cmd1', 'x', 'y']], t3, ['z111/exam/sets/missing.json'], has='not in the sealed catalog')
r = cp.validate([['cmd1', 'gap', ' '], ['cmd1', 'gap2', '   ']], t, [])                                     # E02: intended spaces allowed
assert r['space_only_answers'] == 2
done.append('repeats, alternates, accepted-answers rules, every-exam overlap without exam text, space-only answers')

# --- 3. the journal: every failure step recovers to exactly the old or exactly the new release -----------------------
def jrepo():
    t = Path(mktmp()); (t / 'z111/engine').mkdir(parents=True); (t / 'z111/curriculum').mkdir()
    (t / 'z111/engine/a.json').write_bytes(b'OLD-A'); (t / 'z111/engine/c.json').write_bytes(b'OLD-C')
    return t, t / 'z111/engine'
NEW = {'z111/engine/a.json': b'NEW-A', 'z111/curriculum/b.json': b'NEW-B', 'z111/engine/c.json': b'NEW-C'}
def state(t): return tuple((t / k).read_bytes() if (t / k).exists() else None for k in NEW)
OLD_STATE, NEW_STATE = (b'OLD-A', None, b'OLD-C'), (b'NEW-A', b'NEW-B', b'NEW-C')
for step, after in (('staging', OLD_STATE), ('prepared', OLD_STATE), ('swapping', OLD_STATE), ('swapped', OLD_STATE), ('committed', NEW_STATE)):
    t, eng = jrepo()
    with rj.Lock(eng):
        try: rj.publish(eng, t, NEW, _fault=step); raise AssertionError(step)
        except rj.ReleaseError: pass
        assert rj.pending(eng)
        if step == 'swapping': assert state(t) == (b'NEW-A', None, b'OLD-C')       # really half-swapped before recovery
        how = rj.recover(eng, t)
    assert state(t) == after and not rj.pending(eng), (step, state(t), how)
t, eng = jrepo()
with rj.Lock(eng): rj.publish(eng, t, NEW)
assert state(t) == NEW_STATE and not rj.pending(eng)
t, eng = jrepo()
with rj.Lock(eng):
    try: rj.publish(eng, t, NEW, _fault='swapped')
    except rj.ReleaseError: pass
    (rj.journal_dir(eng) / 'old/0').write_bytes(b'DAMAGED')
    try: rj.recover(eng, t); raise AssertionError('damaged journal recovered')
    except rj.ReleaseError as e: assert 'damaged' in str(e)
t, eng = jrepo()
with rj.Lock(eng):
    try:
        with rj.Lock(eng): raise AssertionError('second exclusive lock')
    except rj.ReleaseError: pass
with rj.Lock(eng, shared=True):
    with rj.Lock(eng, shared=True): pass                                            # trainers may share
    try:
        with rj.Lock(eng): raise AssertionError('release under a running trainer')
    except rj.ReleaseError: pass
done.append('journal: staging/prepared/swapping/swapped roll back, committed rolls forward, damaged copy refused, lock rules')

# --- 4. the real tools in a sandbox ----------------------------------------------------------------------------------
def sandbox(rows, exams=None, settings=None):
    t = Path(mktmp()); (t / 'z111').mkdir()
    shutil.copytree(E, t / 'z111/engine', ignore=shutil.ignore_patterns('__pycache__', '.release*'))
    shutil.copytree(REPO / 'src', t / 'src', ignore=shutil.ignore_patterns('__pycache__'))
    (t / 'z111/curriculum').mkdir(); shutil.copy(REPO / cp.ACCEPTED_FILE, t / cp.ACCEPTED_FILE)
    (t / 'z111/curriculum/plan.json').write_text(json.dumps(rows))
    names = []
    for name, qs in (exams or {}).items():
        (t / 'z111/exam/sets').mkdir(parents=True, exist_ok=True); names.append(f'z111/exam/sets/{name}')
        (t / names[-1]).write_text(json.dumps(dict(items=[dict(prompt=q, answer='x', subject='s') for q in qs])))
    (t / 'z111/exam/sets').mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, '-I', 'exam_catalog.py', 'init'], cwd=t / 'z111/engine', check=True, capture_output=True)
    sets, _ = cp.schedule(len(rows), [], [names[0] if names else ''] * (len(rows) // 100))
    run = json.loads((E / 'r12-run.json').read_text())
    run.update(run_id='sbx', run_dir=str(t / 'runs/sbx'), resource_name='sbx', lessons=len(rows), stop_at=len(rows), lineage=[], sets=sets,
               curriculum_file='z111/curriculum/plan.json', curriculum_sha256='', sealed_exam_file='', g1_exams=[])
    run['growth_groups'] = [dict(run['growth_groups'][0], start=1, end=len(rows))]
    (t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2))
    st = json.loads((E / 'z111-settings.json').read_text()); st.update(settings or dict(share_mode='owner', stop_share=0.5, space_share=0.25))
    (t / 'z111/engine/z111-settings.json').write_text(json.dumps(st, indent=2))
    subprocess.run([sys.executable, '-I', 'make_release_audit.py'], cwd=t / 'z111/engine', check=True, capture_output=True)
    return t
def tool(t, *a): return subprocess.run([sys.executable, '-I', *a], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=180)
def snapshot(t): return {p.relative_to(t).as_posix(): p.read_bytes() for p in (t / 'z111').rglob('*') if p.is_file() and '.release' not in p.name and '__pycache__' not in p.parts}
def py(t, code):
    return subprocess.run([sys.executable, '-I', '-c', 'import sys;sys.path[:0]=[".","../.."]\n' + code], cwd=t / 'z111/engine',
                          capture_output=True, text=True, timeout=180)
copy25 = [['1b-solo', chr(0x41 + i), chr(0x41 + i)] for i in range(25)]
t = sandbox(copy25, exams={'x-exam.json': ['zz-exam']})
r = tool(t, 'release_curriculum.py'); assert r.returncode == 0, r.stderr
rep = json.loads(r.stdout.strip().splitlines()[-1]); assert rep['exams_catalogued'] == 1 and rep['exams_scheduled'] == [] and rep['copy_checked'] == 25
assert sorted(rep['files']) == ['z111/engine/r12-run.json', 'z111/engine/release-audit.json']        # owner mode: settings untouched
b = py(t, 'import trainer_candidate as tc;tc.verify_release_integrity();tc.Trainer().bind_curriculum();print("BOUND")'); assert 'BOUND' in b.stdout, b.stderr
before = snapshot(t)                                                                    # a refused release changes nothing
(t / 'z111/curriculum/plan.json').write_text(json.dumps(copy25[:24] + [['cmd1', 'zz-exam', 'q']])); before['z111/curriculum/plan.json'] = (t / 'z111/curriculum/plan.json').read_bytes()
r = tool(t, 'release_curriculum.py'); assert r.returncode != 0 and 'sealed exam' in r.stderr and 'zz-exam' not in r.stderr, r.stderr
assert snapshot(t) == before
(t / 'z111/curriculum/plan.json').write_text(json.dumps(copy25))
# an interrupted release: the trainer refuses to start; the next release (or --recover) restores and goes on
code = ('import release_journal as rj,release_curriculum as rc,json\nrun=json.loads(open("r12-run.json").read())\n'
        'files,_,_=rc.build(run,json.loads(open("../curriculum/plan.json").read()))\n'
        'with rj.Lock(rc.E):\n  try:rj.publish(rc.E,rc.REPO,files,_fault="swapping")\n  except rj.ReleaseError:print("CRASHED")')
assert 'CRASHED' in py(t, code).stdout
v = py(t, 'import trainer_candidate as tc\ntry:tc.verify_release_integrity()\nexcept PermissionError as e:print("REFUSED",e)')
assert 'REFUSED' in v.stdout and 'journal' in v.stdout, v.stdout + v.stderr
r = tool(t, 'release_curriculum.py', '--recover'); assert r.returncode == 0 and 'rolled back' in r.stdout, r.stdout + r.stderr
b = py(t, 'import trainer_candidate as tc;tc.verify_release_integrity();tc.Trainer().bind_curriculum();print("BOUND")'); assert 'BOUND' in b.stdout, b.stderr
# trainer startup refusals: unlisted engine file, changed accepted answers, set_length not 100, a release holding the lock
(t / 'z111/engine/extra.py').write_text('x=1\n')
v = py(t, 'import trainer_candidate as tc\ntry:tc.verify_release_integrity()\nexcept PermissionError as e:print("REFUSED",e)'); assert 'extra.py' in v.stdout, v.stdout
(t / 'z111/engine/extra.py').unlink()
acc = t / cp.ACCEPTED_FILE; keep = acc.read_bytes(); acc.write_text(json.dumps(dict(entries=[Z('cmd1', 'p', 'q')])))
v = py(t, 'import trainer_candidate as tc\ntry:tc.Trainer().bind_curriculum()\nexcept PermissionError as e:print("REFUSED",e)'); assert 'accepted-answers' in v.stdout, v.stdout
acc.write_bytes(keep)
st = json.loads((t / 'z111/engine/z111-settings.json').read_text()); st['set_length'] = 99; (t / 'z111/engine/z111-settings.json').write_text(json.dumps(st))
v = py(t, 'import trainer_candidate as tc\ntry:tc.Trainer().bind_curriculum()\nexcept PermissionError as e:print("REFUSED",e)'); assert 'set_length' in v.stdout, v.stdout
st['set_length'] = 100; (t / 'z111/engine/z111-settings.json').write_text(json.dumps(st, indent=2))
with rj.Lock(t / 'z111/engine'):
    v = py(t, 'import trainer_candidate as tc\ntry:tc.launch("/nonexistent",tc.RELEASE)\nexcept PermissionError as e:print("REFUSED",e)')
    assert 'REFUSED' in v.stdout and 'release lock' in v.stdout, v.stdout + v.stderr
done.append('release tool: validates every exam, refused release changes nothing, interrupted release blocks the trainer and recovers; trainer refuses unlisted file, changed accepted answers, set_length 99, a held release lock')
# --use (Workshop attach) and continue_pack, with the run's writer lock respected
t = sandbox(copy25)
staged = t / 'staged.json'; staged.write_text(json.dumps(copy25 + [['cmd1', 'Zed, tu', 'rn.']] * 25))
r = tool(t, 'release_curriculum.py', '--use', str(staged), '--as', 'W001.json', '--note', 'sandbox attach'); assert r.returncode == 0, r.stderr
run = json.loads((t / 'z111/engine/r12-run.json').read_text())
assert run['lessons'] == 50 and run['curriculum_file'] == 'z111/curriculum/plans/W001.json' and run['curriculum_note'] == 'sandbox attach' and run['curriculum_sha256']
root = Path(run['run_dir']); root.mkdir(parents=True); (root / 'joint-00025.json').write_text('{}')
pack = t / 'pack.json'; pack.write_text(json.dumps([['1b-solo', 'A', 'A']] * 25))
with open(root / '.writer.lock', 'a') as lk:
    fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    for args in (('release_curriculum.py',), ('continue_pack.py', str(pack), 'p1')):
        r = tool(t, *args); assert r.returncode != 0 and 'training' in r.stderr, (args, r.stderr)
r = tool(t, 'continue_pack.py', str(pack), 'p1'); assert r.returncode == 0, r.stderr
run = json.loads((t / 'z111/engine/r12-run.json').read_text())
assert run['lessons'] == 50 and run['curriculum_file'] == 'z111/curriculum/plans/plan-00050-p1.json' and run['lineage'][-1]['lessons_kept'] == 25
assert json.loads((t / 'z111/curriculum/plans/W001.json').read_text())[-1] == ['cmd1', 'Zed, tu', 'rn.']               # old plan untouched
r = tool(t, 'continue_pack.py', str(pack), 'p2', '--keep-all', '--allowances', '700,500'); assert r.returncode == 0, r.stderr
run = json.loads((t / 'z111/engine/r12-run.json').read_text()); assert run['lessons'] == 75 and run['growth_groups'][-1]['allowances'] == [700, 500]
b = py(t, 'import trainer_candidate as tc;tc.verify_release_integrity();print(len(tc.Trainer().bind_curriculum()))'); assert b.stdout.strip().endswith('75'), b.stderr
bad = t / 'bad.json'; bad.write_text(json.dumps([['1b-solo', 'A', 'B']] * 25)); before = snapshot(t)
r = tool(t, 'continue_pack.py', str(bad), 'p3'); assert r.returncode != 0 and 'copy lesson' in r.stderr and snapshot(t) == before
done.append('--use attach, continue_pack (drop tail / --keep-all / --allowances), refused while the writer lock is held, refused pack changes nothing')
# --- 5. the Workshop no longer blocks repeats or shows exam text --------------------------------------------------------
ws = (REPO / 'z111/app/pit/workshop.py').read_text()
assert 'questions appear twice' not in ws and 'are sealed-exam prompts, e.g.' not in ws and 'already taught to this model' not in ws
assert "spec_from_file_location('curriculum_policy'" in ws and "'continue_pack.py'" in ws and "'--use'" in ws
done.append('Workshop: engine checks, engine release tools')
print('PASS release safety:', len(done), 'groups'); [print('  ', d) for d in done]
