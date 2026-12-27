"""Batch 02 (Zeddybase, approved by Zed 2026-12-26): B01 Sleep logging, C01 maintenance audit, C02/C03 newborn protection in
consolidation and use-rule pruning, C04 position-level retention, F04 birth_protection_sleeps, F03/F07 settings roles, exam
schema, seed 0. Tiny hand-built models and sandboxes only: nothing is trained on a curriculum, nothing launched."""
import atexit, copy, json, math, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path[:0] = [str(E), str(REPO)]
import sleep_transaction as st_mod
from sleep_transaction import cycle, anchor
from connected_governance import Controller
from engine_candidate import CompletionBranch
from src.core.raw_checkpoint import GenericAdam
import maintenance_candidate as mc, use_prune as up, settings_policy as sp, sleep_diagnostics as sd, curriculum_policy as cp
_tmp = []
def mktmp():
    d = tempfile.mkdtemp(prefix='zb-test-', dir='/tmp'); _tmp.append(d); return Path(d)
atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _tmp])
done = []
def model(weights):
    m = CompletionBranch()
    for k, v in weights.items(): m.params[k] = np.array([float(v)])
    return m, GenericAdam(m.params, 1200)

# --- B01: every Sleep reports each stage's decision and why it was kept or rolled back -------------------------------------
m, o = model({}); c = Controller(m, o); items = {1: (b"a=", b"a", None), 2: (b"b=", b"b", None)}
meta = {"sleep_updates": 0, "reward_births": {}}; before = anchor(m, o, 100)
r = cycle(c, items, [1, 2], meta, 100, lambda *a: False)
d = r['decision']; assert not r['accepted'] and anchor(m, o, 100) == before and d['committed'] is False and d['refused_by'], d
r = cycle(c, items, [1, 2], meta, 100, lambda *a: True); d = r['decision']
assert r['accepted'] and d['committed'] and d['refused_by'] is None and set(d) >= {'ordinary', 'structural', 'rehabilitation', 'final_retention_ok', 'lost_lessons', 'gained_lessons', 'positions'}
att = r['structural']['attempts']; assert att and all('checks' in a and 'inner_guard' in a for a in att), att[:1]
assert set(att[0]['checks']) == {'level_2_plus', 'answers', 'context', 'loss', 'margin', 'improves'} and set(att[0]['inner_guard']) == {'transfers', 'blocked'}
# SYNTHETIC outer-gate case: a fake structural stage claims success but breaks a right answer; the final check must roll back.
m, o = model({'d:61:97': 5, 'd:97:256': 5}); c = Controller(m, o); items = {1: (b"=", b"a", None)}
assert 1 in c.assess(items)['retained']
real = st_mod.reorganize
def fake(tm, to, md, seqs, seen, audit, gate, wake, **kw):
    tm.params['d:97:256'][:] = 0.; return dict(accepted=True, added=[], attempts=[], synthetic=True)
st_mod.reorganize = fake
try:
    before = anchor(m, o, 100); r = cycle(c, items, [1], {"sleep_updates": 0, "reward_births": {}}, 100, lambda *a: True)
finally: st_mod.reorganize = real
d = r['decision']
assert not r['accepted'] and d['structural'] and d['refused_by'] == 'final check: right answers lost' and d['lost_lessons'] == [1], d
assert d['positions']['lessons']['1']['lost'] == [1] and d['positions']['lessons']['1']['eos_position'] == 1      # the stop position
assert anchor(m, o, 100) == before and float(m.params['d:97:256'][0]) == 5.                                         # learning state untouched
m2, _ = model({'d:61:97': 5, 'd:97:256': 5}); snap = copy.deepcopy(m2.params); sat = copy.deepcopy(getattr(m2, 'sat_counts', None))
sd.report(m2, m2, {1: (b"=", b"a", None)}, [1])
assert all(np.array_equal(snap[k], m2.params[k]) for k in snap) and getattr(m2, 'sat_counts', None) == sat         # diagnostics are read-only
done.append('B01: decision logged for rejected and accepted Sleeps; structural checks and inner-guard counts per trial; synthetic outer-gate rollback names lost lesson and lost stop position; learning state untouched; diagnostics read-only')

# --- C01 / C02: maintenance audit; consolidation skips any group with a protected participant ----------------------------
m, o = model({'d:97:98': 5, 'd:98:256': 5, 'd:5:6': 0.001}); seqs = [([97, 98, 256], 1)]
r = mc.maintain(m, o, seqs, 100, {}, {'d:5:6': 0, 'd:97:98': 99, 'd:98:256': 99})
assert r['committed'] and r['pruned'] == 1 and r['removed'][0]['key'] == 'd:5:6' and 'unchanged 50+' in r['removed'][0]['reason'], r
m, o = model({'d:97:98': 5, 'd:98:256': 5, 'd:5:6': 0.001})
r = mc.maintain(m, o, seqs, 100, {}, {'d:5:6': 0, 'd:97:98': 99, 'd:98:256': 99}, protected=frozenset({'d:5:6'}))
assert r['pruned'] == 0 and 'd:5:6' in m.params, r
pair = {'i:97:1': .5, 'o:1:98': 1., 'i:97:2': .5, 'o:2:98': 1.}
m, o = model(pair); log = []; n = mc.consolidate(m, o, set(), log)
assert n == 2 and log[0]['kind'] == 'merge' and len(m.params) == 2, (n, log)                                          # unprotected: merged
for prot in ({'o:2:98'}, {'i:97:1'}):                                                                                    # a removed unit / the survivor
    m, o = model(pair); log = []; n = mc.consolidate(m, o, prot, log)
    assert n == 0 and log == [dict(kind='merge_skipped_protected', units=[1, 2])] and set(m.params) == set(pair), (prot, n, log)
done.append('C01: committed removals logged with key, value and reason; newborn-protected weight not pruned; C02: protected survivor or removed unit skips the whole merge group')

# --- C03 / C04: use-rule pruning keeps right POSITIONS, and never removes newborn weights ----------------------------------
base = {'d:61:97': .98, 'd:61:96': .99, 'i:61:5': .02, 'i:97:5': 3., 'o:5:97': 1., 'd:97:98': .5, 'd:98:256': 1.}
seqs = [([61, 97, 98, 256], 1)]
def run(weights, **kw):
    m, o = model(weights); frozen = tuple(k for k in m.params if k != 'o:5:97')
    return up.use_prune(m, o, seqs, frozen=frozen, **kw), m
e0 = up._ev(model(base)[0], model(base)[0].edges(), *seqs[0]); w2 = dict(base); w2.pop('o:5:97'); m2 = model(w2)[0]
e1 = up._ev(m2, m2.edges(), *seqs[0])
assert e0[1] == e1[1] == 2 and e0[2] == frozenset({0, 2}) and e1[2] == frozenset({1, 2}) and e1[0] - e0[0] <= e0[0] * up.TOL  # same count, swapped position, inside the 0.5% loss budget: the old count rule would pass it
r, m = run(base); assert r['removed'] == [] and 'o:5:97' in m.params, r                                                # C04: the swap is refused
gain = dict(base, **{'d:61:96': .5})                                                                                     # removal only gains a position
r, m = run(gain); assert r['removed'] == ['o:5:97'], r
r, m = run(gain, protected=frozenset({'o:5:97'})); assert r['removed'] == [], r                                         # C03: newborn kept
src = (E / 'owner_pause_candidate.py').read_text(); assert 'protected=birth_protected(t.meta))  # Zeddybase C03' in src
done.append('C04: equal right-byte count with a swapped position refused (the old count rule would have passed it); pure gain removed; C03: newborn not use-pruned; boundary call passes protection')

# --- F04: birth protection from the setting, exactly 2, boundary after the 2nd accepted Sleep ------------------------------
meta = {'sleep_cycles': 2, 'birth_sleeps': {'a': 1, 'b': 0}}
assert mc.birth_protected(meta) == {'a'}                                         # born in Sleep 1: protected until 2 more accepted Sleeps
meta['sleep_cycles'] = 3; assert mc.birth_protected(meta) == set()
keep = mc.SETTINGS['birth_protection_sleeps']; mc.SETTINGS['birth_protection_sleeps'] = 3
try: assert mc.birth_protected({'sleep_cycles': 3, 'birth_sleeps': {'a': 1}}) == {'a'}   # proves the setting is what is read
finally: mc.SETTINGS['birth_protection_sleeps'] = keep
done.append('F04: protection read from the setting; boundary after the 2nd accepted Sleep since birth')

# --- F03 / F07: settings roles, one validator ------------------------------------------------------------------------------
S = json.loads((E / 'z111-settings.json').read_text()); sp.validate(S)
def bad(**kw):
    t = copy.deepcopy(S)
    for k, v in kw.items():
        if v is DEL: t.pop(k)
        else: t[k] = v
    try: sp.validate(t); return False
    except sp.SettingsError: return True
DEL = object()
for kw in (dict(new_knob=1), dict(seed=DEL), dict(seed=True), dict(seed=-1), dict(seed=1.5), dict(share_mode='Owner'),
           dict(stop_share=float('nan')), dict(stop_share=0), dict(stop_share=1.5), dict(space_share=True), dict(reward_step_pct=True),
           dict(reward_step_pct=3.0), dict(reward_step_pct=6), dict(steep_hit_cap_per_set=21), dict(birth_fraction=0.34),
           dict(birth_protection_sleeps=3), dict(birth_protection_sleeps=2.0), dict(birth_protection_sleeps=True), dict(eos_gate=0),
           dict(set_length=100.0), dict(sleep_answers_lost_max=11), dict(latch_alarm={'activation': .9}), dict(runaway_cap_chars=9),
           dict(watch_keys=['d:256:1']), dict(watch_keys=['x:1:2']), dict(watch_keys=['d:01:2']), dict(watch_keys=['d:1:257']),
           dict(watch_keys=['d:1:2', 'd:1:2']), dict(changes='x'), dict(share_rule=3)):
    assert bad(**kw), kw
for kw in (dict(seed=0), dict(seed=28), dict(share_mode='auto_balanced'), dict(watch_keys=['o:5:256', 'r:3:3', 'i:255:7']),
           dict(extra_note='prose is fine'), dict(stop_share=1), dict(reward_step_pct=5)):
    assert not bad(**kw), kw
done.append('F03/F07: 30 invalid cases refused (unknown/missing keys, bool or float for whole numbers, seed -1/1.5/true, fixed values moved, bad watch keys); seed 0 and both share modes valid')

# --- sandbox: owner.py clean refusals, release and trainer use the same validator, seed 0, exam schema ----------------------
def sandbox(exam_items, settings=None):
    t = mktmp(); (t / 'z111').mkdir()
    shutil.copytree(E, t / 'z111/engine', ignore=shutil.ignore_patterns('__pycache__', '.release*'))
    shutil.copytree(REPO / 'src', t / 'src', ignore=shutil.ignore_patterns('__pycache__'))
    (t / 'z111/curriculum/plans').mkdir(parents=True); shutil.copy(REPO / cp.ACCEPTED_FILE, t / cp.ACCEPTED_FILE)
    (t / 'z111/exam/sets').mkdir(parents=True); shutil.copy(REPO / 'z111/exam/exam_g1.py', t / 'z111/exam/exam_g1.py')
    (t / 'z111/exam/sets/s1-exam.json').write_text(json.dumps(dict(packet='s1', items=exam_items)))
    (t / 'z111/exam/sets/reserve-exam.json').write_text(json.dumps(dict(items=[dict(prompt='reserve only')])))   # prompt-only, never scheduled
    tool(t, 'exam_catalog.py', 'init', check=True)
    run = json.loads((E / 'r12-run.json').read_text())
    run.update(run_id='sbx', run_dir=str(t / 'runs/sbx'), resource_name='sbx', lessons=0, stop_at=0, curriculum_file='', sets=[], g1_exams=[])
    (t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2))
    s = copy.deepcopy(S); s.update(settings or {}); (t / 'z111/engine/z111-settings.json').write_text(json.dumps(s, indent=2) + '\n')
    tool(t, 'make_release_audit.py', check=True); (t / 'runs').mkdir(); return t
def tool(t, *a, check=False):
    r = subprocess.run([sys.executable, '-I', *a], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=180)
    if check: assert r.returncode == 0, (a, r.stderr)
    return r
def owner(t, *a): return subprocess.run([sys.executable, '-I', 'z111/engine/owner.py', *a], cwd=t, capture_output=True, text=True, timeout=120)
def attach(t, n, exams=()):
    s = t / 'staged.json'; s.write_text(json.dumps([['1b-solo', chr(0x4e00 + i), chr(0x4e00 + i)] for i in range(n)]))
    return tool(t, 'release_curriculum.py', '--use', str(s), '--as', 'p1.json', *[x for e in exams for x in ('--exam', e)])
GOOD = [dict(prompt='exam q', answer='a', subject='s')]
t = sandbox(GOOD, dict(seed=0))
assert attach(t, 100, ['z111/exam/sets/s1-exam.json']).returncode == 0
b = subprocess.run([sys.executable, '-I', '-c', 'import sys;sys.path[:0]=[".","../.."];import trainer_candidate as tc;t=tc.Trainer();t.bind_curriculum();print("SEED",t.meta["seed"])'],
                   cwd=t / 'z111/engine', capture_output=True, text=True, timeout=120)
assert 'SEED 0' in b.stdout, b.stderr                                                    # seed 0 is valid and kept as 0
for args, want in ((('set', 'reward_step_pct', 'True'), 'whole number'), (('set', 'reward_step_pct', '3.0'), 'whole number'),
                   (('set', 'reward_step_pct', '6'), '1 to 5'), (('set', 'no_such', '1'), 'settable'), (('watch', 'add', 'd:256:1'), 'input byte'),
                   (('watch', 'add', 'q:1:1'), 'look like')):
    r = owner(t, *args); assert r.returncode != 0 and want in r.stderr and 'Traceback' not in r.stderr, (args, r.stderr)
assert owner(t, 'set', 'reward_step_pct', '3').returncode == 0 and owner(t, 'watch', 'add', 'o:5:256').returncode == 0
s = json.loads((t / 'z111/engine/z111-settings.json').read_text()); assert s['reward_step_pct'] == 3 and s['watch_keys'] == ['o:5:256']
f = t / 'z111/engine/z111-settings.json'; s['new_knob'] = 1; f.write_text(json.dumps(s, indent=2) + '\n'); tool(t, 'make_release_audit.py', check=True)
b = subprocess.run([sys.executable, '-I', '-c', 'import sys;sys.path[:0]=[".","../.."];import trainer_candidate as tc;tc.Trainer().bind_curriculum()'],
                   cwd=t / 'z111/engine', capture_output=True, text=True, timeout=120)
assert 'unknown setting' in b.stderr, b.stderr                                            # trainer refuses
r = tool(t, 'release_curriculum.py'); assert r.returncode != 0 and 'unknown setting' in r.stderr, r.stderr   # release refuses before publishing
t = sandbox([dict(prompt='exam q', answer='a')])                                           # an exam item without a subject
r = attach(t, 100, ['z111/exam/sets/s1-exam.json']); assert r.returncode != 0 and 'needs non-empty prompt, answer and subject' in r.stderr and 'exam q' not in r.stderr, r.stderr
t = sandbox(GOOD); assert attach(t, 100, ['z111/exam/sets/s1-exam.json']).returncode == 0   # reserve-only prompt-only exam stays fine
(t / 's2-staged.json').write_text(json.dumps(dict(items=[dict(prompt='q2', answer='a')])))   # Batch 04 C1: staged outside the exam folders
r = tool(t, 'exam_catalog.py', 'add', str(t / 's2-staged.json'), '--as', 's2-exam.json'); assert r.returncode != 0 and 'subject' in r.stderr, r.stderr
assert not (t / 'z111/exam/sets/s2-exam.json').exists()
done.append('owner.py: true, 3.0, 6, unknown name, bad watch keys refused cleanly (no traceback); good values published; trainer and release refuse an unknown setting; seed 0 binds; exam without subject refused for scheduling and for catalog add; reserve-only exam unaffected')

# --- Remediation B2-R1: stale activity in use-rule pruning (GPT's reproduction, exact) ------------------------------------
W7 = {'i:65:1': 1., 'r:1:5': .01, 'i:66:5': -.01 * math.tanh(1.), 'o:5:67': 10., 'd:66:67': .03, 'd:66:68': .02, 'd:67:256': 1.}
s7 = [65, 66, 67, 256]; p7 = 2; cand = ('i:66:5', 'o:5:67', 'd:66:67')
m, o = model(W7); e0 = up._ev(m, m.edges(), s7, p7)
assert e0[2] == frozenset({0, 1}) and abs(e0[0] - 5.037506462400483) < 1e-12 and up._active(m, m.edges(), s7) == {1}
r = up.use_prune(m, o, [(s7, p7)], frozen=tuple(k for k in W7 if k not in cand))
ef = up._ev(m, m.edges(), s7, p7)
assert sorted(r['removed']) == ['d:66:67', 'i:66:5'] and 'o:5:67' in m.params, r                       # o:5:67 kept now
assert ef[2] == frozenset({0, 1}) and abs(ef[0] - 5.014522168389769) < 1e-12 and abs(r['mean_loss_after'] - ef[0]) < 1e-12, (ef, r)
# fail closed: force the old stale behaviour (activity never refreshed) and prove the full final check undoes everything
real_active = up._active; first_act = {}
def stale(m_, e_, s_):
    key = tuple(s_); first_act.setdefault(key, real_active(m_, e_, s_)); return first_act[key]
m, o = model(W7); before = {k: float(v[0]) for k, v in m.params.items()}; up._active = stale
try:
    try: up.use_prune(m, o, [(s7, p7)], frozen=tuple(k for k in W7 if k not in cand)); raise AssertionError('stale prune not caught')
    except RuntimeError as ex: assert 'refused and undone' in str(ex) and '1 lesson' in str(ex), ex
finally: up._active = real_active
assert {k: float(v[0]) for k, v in m.params.items()} == before and set(o.m) >= set(before)                # nothing removed
done.append('B2-R1: GPT seven-weight case now keeps o:5:67 (right positions {0,1}, reported loss = real loss 5.014522); with stale activity forced, the full final check refuses and restores every weight')

# --- B2-R2 bind checks scheduled exam schemas; B2-R3 share mode birth-locked on resume; B2-R4 full positions -------------
t = sandbox(GOOD); assert attach(t, 100, ['z111/exam/sets/s1-exam.json']).returncode == 0
ex = t / 'z111/exam/sets/s1-exam.json'; ex.write_text(json.dumps(dict(packet='s1', items=[dict(prompt='exam q', answer='a')])))
(t / cp.CATALOG_FILE).unlink(); tool(t, 'exam_catalog.py', 'init', check=True)                      # hash-consistent catalog by hand
rf = t / 'z111/engine/r12-run.json'; run = json.loads(rf.read_text())
run['sealed_catalog_sha256'] = cp.load_catalog(t)[2]; rf.write_text(json.dumps(run, indent=2)); tool(t, 'make_release_audit.py', check=True)
b = subprocess.run([sys.executable, '-I', '-c', 'import sys;sys.path[:0]=[".","../.."];import trainer_candidate as tc;tc.Trainer().bind_curriculum()'],
                   cwd=t / 'z111/engine', capture_output=True, text=True, timeout=120)
assert 'needs non-empty prompt, answer and subject' in b.stderr and 'exam q' not in b.stderr, b.stderr
t = sandbox(GOOD); assert attach(t, 100, ['z111/exam/sets/s1-exam.json']).returncode == 0
root = t / 'runs/sbx'
root.mkdir(parents=True)
code = 'import sys;from pathlib import Path;sys.path[:0]=[".","../.."];import trainer_candidate as tc;x=tc.Trainer();x.bind_curriculum();x.save(Path(sys.argv[1]));print("SAVED",x.meta["share_mode"])'
b = subprocess.run([sys.executable, '-I', '-c', code, str(root)], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=180)
assert 'SAVED owner' in b.stdout, b.stdout + b.stderr
f = t / 'z111/engine/z111-settings.json'; st2 = json.loads(f.read_text()); st2['share_mode'] = 'auto_balanced'; f.write_text(json.dumps(st2, indent=2) + '\n')
code = 'import sys;sys.path[:0]=[".","../.."];import trainer_candidate as tc\ntry:tc._launch(sys.argv[1],tc.RELEASE)\nexcept ValueError as e:print("REFUSED",e)'
b = subprocess.run([sys.executable, '-I', '-c', code, str(root)], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=180)
assert 'REFUSED share_mode differs' in b.stdout, b.stdout + b.stderr
mm, _ = model({'d:61:97': 5}); many = {k: (b'=', b'a', None) for k in range(25)}
rep = sd.report(mm, mm, many, list(many)); assert rep['total'] == rep['shown'] == 25 and len(rep['lessons']) == 25
src = (E / 'sleep_transaction.py').read_text(); assert 'limit=None' in src and 'trial rolled back (diagnostic record only' in src
done.append('B2-R2: bind refuses a scheduled exam without subject even with a hand-made consistent catalog; B2-R3: a save born in owner mode refuses to resume in auto_balanced; B2-R4: positions for all 25 lessons, status recorded')
print('PASS Batch 02:', len(done), 'groups'); [print('  ', x) for x in done]
