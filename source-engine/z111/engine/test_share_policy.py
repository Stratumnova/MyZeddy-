"""Share policy parity (Zeddybase Batch 01, 2026-12-26). The same settings go through the REAL release_curriculum.py,
the REAL owner.py set and the REAL trainer curriculum binding, inside a throwaway sandbox copy of this engine.
They must accept and refuse exactly the same cases. Trains nothing; never touches this repo's run file or settings."""
import json, math, shutil, subprocess, sys, tempfile
from fractions import Fraction
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path.insert(0, str(E))
import share_policy as sp

# --- 1. the pure module -------------------------------------------------------------------------------------------
assert sp.auto_value(Fraction(1)) == 0.25 and sp.auto_value(Fraction(1, 2)) == 0.125 and sp.auto_value(Fraction(1, 4)) == 0.062
assert sp.auto_value(Fraction(2, 100)) == 0.005 and sp.auto_value(Fraction(103333, 1000000)) == 0.025
for low in (Fraction(8, 1000), Fraction(9, 1000), Fraction(1, 1000)):          # E05: floor 0.005 above the ceiling -> refuse
    try: sp.auto_value(low); raise AssertionError(low)
    except sp.ShareError as e: assert 'cannot release' in str(e)
assert sp.auto_value(Fraction(10, 1000)) == 0.005                               # ceiling exactly 0.005: allowed
for bad in (True, False, '0.5', None, float('nan'), float('inf'), -float('inf')):
    try: sp.exact('stop_share', bad); raise AssertionError(bad)
    except sp.ShareError: pass
assert sp.exact('x', 0.029) == Fraction(29, 1000) and sp.exact('x', 1) == 1
try: sp.fair_share([['k', 'q', '']]); raise AssertionError('empty answer counted')
except sp.ShareError as e: assert 'stop-only' in str(e)

# --- 2. sandbox: a throwaway copy of the engine with a fixture plan ------------------------------------------------
def plan(top, n=100):
    """n lessons; the most common answer byte ('a') appears `top` times; the other answers cycle through the other 126
    single bytes 0x01-0x7f, so none of them appears more often than 'a' (checked)."""
    rows = [['fixture', f'q{i}', 'a'] for i in range(top)]
    others = [chr(c) for c in range(1, 128) if chr(c) != 'a']
    rows += [['fixture', f'q{top + i}', others[i % len(others)]] for i in range(n - top)]
    assert sp.fair_share(rows) == Fraction(min(top, n), n), (top, n)
    return rows

def sandbox(tmp, rows, settings):
    t = Path(tmp); (t / 'z111').mkdir(); shutil.copytree(E, t / 'z111/engine', ignore=shutil.ignore_patterns('__pycache__', '.release*'))
    shutil.copytree(REPO / 'src', t / 'src', ignore=shutil.ignore_patterns('__pycache__'))
    (t / 'z111/curriculum').mkdir(); (t / 'z111/curriculum/plan.json').write_text(json.dumps(rows))
    (t / 'z111/exam/sets').mkdir(parents=True)                                      # R3: one sandbox sealed exam, catalogued
    (t / 'z111/exam/sets/sbx-exam.json').write_text(json.dumps(dict(packet='sbx', items=[dict(prompt='sbx-only question', answer='x', subject='s')])))
    subprocess.run([sys.executable, '-I', 'exam_catalog.py', 'init'], cwd=t / 'z111/engine', check=True, capture_output=True)
    import curriculum_policy as cpol
    sets, _ = cpol.schedule(len(rows), [], ['z111/exam/sets/sbx-exam.json'] * (len(rows) // 100))
    run = json.loads((E / 'r12-run.json').read_text())
    run.update(run_id='sbx', run_dir=str(t / 'runs/sbx'), resource_name='sbx', lessons=len(rows), stop_at=len(rows),
               curriculum_file='z111/curriculum/plan.json', curriculum_sha256='', sets=sets, sealed_exam_file='', g1_exams=[])
    run['growth_groups'] = [dict(run['growth_groups'][0], start=1, end=len(rows))] if run.get('growth_groups') else []
    (t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2))
    st = json.loads((E / 'z111-settings.json').read_text()); st.update(settings)
    for k in [k for k, v in settings.items() if v is DELETE]: st.pop(k)
    (t / 'z111/engine/z111-settings.json').write_text(json.dumps(st, indent=2))
    return t

DELETE = object()
def run(t, *args):
    return subprocess.run([sys.executable, '-I', *args], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=120)

def release(t): return run(t, 'release_curriculum.py').returncode == 0
def owner_set(t, name, value): return subprocess.run([sys.executable, '-I', 'z111/engine/owner.py', 'set', name, value], cwd=t,
                                                       capture_output=True, text=True, timeout=120).returncode == 0
def trainer_binds(t):
    code = 'import sys;sys.path[:0]=[".","../.."];import trainer_candidate as tc;tc.Trainer().bind_curriculum();print("BOUND")'
    r = subprocess.run([sys.executable, '-I', '-c', code], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=120)
    return r.returncode == 0 and 'BOUND' in r.stdout

def released_sandbox(tmp, rows):
    """Release once in owner mode at a safe value, so the trainer has a locked plan to bind against."""
    t = sandbox(tmp, rows, dict(share_mode='owner', stop_share=0.001, space_share=0.001)); assert release(t), run(t, 'release_curriculum.py').stderr
    return t

def put(t, **kw):
    f = t / 'z111/engine/z111-settings.json'; st = json.loads(f.read_text())
    for k, v in kw.items():
        if v is DELETE: st.pop(k, None)
        else: st[k] = v
    f.write_text(json.dumps(st, indent=2))

rows20 = plan(20)                       # fair 0.2, auto cap 0.1
rows_third = plan(100, 300)              # fair 1/3, auto cap 1/6 = 0.1666...
rows_low = plan(1, 125)                  # fair 0.008, auto ceiling 0.004 < floor 0.005
results = []

# --- 3. owner mode: release, owner.py set and the trainer must all agree -------------------------------------------
OWNER_CASES = [  # (stop, space, valid)
    (0.5, 0.25, True), (1.0, 1.0, True), (1, 1, True), (0.001, 0.001, True), (1.0000001, 0.25, False), (0.5, 1.5, False),
    (0, 0.25, False), (-0.1, 0.25, False), (True, 0.25, False), ('0.5', 0.25, False), (float('nan'), 0.25, False),
    (float('inf'), 0.25, False),
]
for stop, space, valid in OWNER_CASES:
    with tempfile.TemporaryDirectory() as tmp:
        t = sandbox(tmp, rows20, dict(share_mode='owner', stop_share=stop, space_share=space)); r = release(t)
    with tempfile.TemporaryDirectory() as tmp:
        t = released_sandbox(tmp, rows20); put(t, share_mode='owner', stop_share=stop, space_share=space); b = trainer_binds(t)
    with tempfile.TemporaryDirectory() as tmp:
        t = released_sandbox(tmp, rows20); put(t, share_mode='owner', space_share=0.001)
        o = owner_set(t, 'stop_share', repr(stop) if not isinstance(stop, str) else stop) if not isinstance(stop, bool) else False
    results.append(('owner', stop, space, valid, r, b, o))
    assert r == b == valid, (stop, space, valid, r, b)
    if not isinstance(stop, (bool, str)) and not isinstance(space, str) and 0 < space <= 1: assert o == valid, (stop, o)  # the CLI always gets text, so '0.5' is a valid CLI value

# --- 4. bad or missing mode: refused by all three ------------------------------------------------------------------
for mode in ('Owner', 'auto', '', None, DELETE):
    with tempfile.TemporaryDirectory() as tmp:
        t = sandbox(tmp, rows20, dict(share_mode=mode, stop_share=0.05, space_share=0.05)); r = release(t)
    with tempfile.TemporaryDirectory() as tmp:
        t = released_sandbox(tmp, rows20); put(t, share_mode=mode, stop_share=0.05, space_share=0.05); b = trainer_binds(t)
    with tempfile.TemporaryDirectory() as tmp:
        t = released_sandbox(tmp, rows20); put(t, share_mode=mode); o = owner_set(t, 'stop_share', '0.05')
    results.append(('mode', mode if mode is not DELETE else 'missing', r, b, o))
    assert not r and not b and not o, (mode, r, b, o)

# --- 5. auto mode: release computes the value; owner.py and the trainer enforce half the fair share exactly ----------
with tempfile.TemporaryDirectory() as tmp:
    t = sandbox(tmp, rows20, dict(share_mode='auto_balanced', stop_share=0.9, space_share=0.9)); assert release(t)
    st = json.loads((t / 'z111/engine/z111-settings.json').read_text()); assert st['stop_share'] == st['space_share'] == 0.05, st
    assert trainer_binds(t); results.append(('auto release fair 0.2', st['stop_share'], True))
for rows, value, valid in ((rows20, 0.1, True), (rows20, 0.1000001, False), (rows20, 0.05, True),
                           (rows_third, 0.166666, True), (rows_third, 0.166667, False), (rows_third, 0.1666666666666667, False)):
    with tempfile.TemporaryDirectory() as tmp:
        t = released_sandbox(tmp, rows); put(t, share_mode='auto_balanced', stop_share=value, space_share=value); b = trainer_binds(t)
    with tempfile.TemporaryDirectory() as tmp:
        t = released_sandbox(tmp, rows); put(t, share_mode='auto_balanced', stop_share=0.005, space_share=value)
        o = owner_set(t, 'stop_share', repr(value))
    results.append(('auto cap', float(sp.fair_share(rows)), value, valid, b, o))
    assert b == o == valid, (value, valid, b, o)

# --- 6. E05: auto release with the floor above the cap is refused; owner mode on the same plan is fine ---------------
with tempfile.TemporaryDirectory() as tmp:
    t = sandbox(tmp, rows_low, dict(share_mode='auto_balanced', stop_share=0.005, space_share=0.005))
    r = run(t, 'release_curriculum.py'); assert r.returncode != 0 and 'cannot release' in (r.stderr + r.stdout), r.stderr[-300:]
    assert json.loads((t / 'z111/engine/r12-run.json').read_text())['curriculum_sha256'] == '', 'refused release wrote a lock'
with tempfile.TemporaryDirectory() as tmp:
    t = sandbox(tmp, rows_low, dict(share_mode='owner', stop_share=0.5, space_share=0.25)); assert release(t)
results.append(('E05 fair 0.008', 'auto refused, owner released'))

# --- 7. owner shares 0.5 / 0.25 on a 900-lesson plan whose fair share is 93/900 = 0.103333 (the shape of the old seed 28
#        set 9 plan; Batch 04 S4: a self-contained fixture, no file of any other line is read) -------------------------
rows9 = plan(93, 900)
with tempfile.TemporaryDirectory() as tmp:
    t = sandbox(tmp, rows9, dict(share_mode='owner', stop_share=0.5, space_share=0.25)); assert release(t) and trainer_binds(t)
assert sp.display(sp.fair_share(rows9)) == 0.103333
results.append(('owner 0.5/0.25 on a 900-lesson fixture, fair share 0.103333', 'released and bound'))
print('PASS share policy parity:', len(results), 'cases; release, owner.py and the trainer agree on every one')
for r in results: print('  ', r)
