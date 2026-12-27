"""seed 26 + seed 27 rules, used by seed 28 (Zed 2026-12-25): relaxed memory test with loops at 0.3, runaway cap 8 characters, balanced stop/space share."""
import json, math
from pathlib import Path
import numpy as np
E = Path(__file__).resolve().parent
S = json.loads((E / 'z111-settings.json').read_text())
assert isinstance(S['seed'], int) and not isinstance(S['seed'], bool) and S['seed'] >= 0 and S['share_mode'] in ('auto_balanced', 'owner') and S['runaway_cap_chars'] == 8
src = (E / 'structural_candidate.py').read_text()
assert "trial[f'r:{j}:{j}']=.3" in src and "keep=level>=2 and answers_ok and context_ok and loss_ok and margin_ok and improves" in src and "recurrent_gain>1e-8 and" not in src
import completion_candidate as cc
from engine_candidate import *
assert cc.RUNAWAY_CAP == 8
m = Model() if 'Model' in dir() else None
if m is not None:
    m.params['d:97:97'] = np.array([5.])          # a -> a forever: a runaway
    o = cc.observe(m, b'a', 64)
    assert not o.terminated and len(o.raw.decode()) == 8, o
    m.params['d:226:130'] = np.array([5.]); m.params['d:130:172'] = np.array([5.]); m.params['d:172:226'] = np.array([6.]); m.params['d:97:226'] = np.array([6.])
    o = cc.observe(m, b'a', 64)
    assert len(o.raw.decode('utf-8', 'replace')) <= 8, o   # counted in characters, not bytes
rel = (E / 'release_curriculum.py').read_text()
assert "auto_balanced" in rel
# Zeddybase Batch 01: the auto value now comes from share_policy.py. Same values as before for every case that was valid;
# E05 (Zed 2026-12-26): fair 0.008 used to give 0.004 (below the 0.005 floor); it is now refused instead.
import sys; sys.path.insert(0, str(E)); import share_policy as sp; from fractions import Fraction as F
assert sp.auto_value(F(1)) == 0.25 and sp.auto_value(F(1, 2)) == 0.125 and sp.auto_value(F(1, 4)) == 0.062 and sp.auto_value(F(2, 100)) == 0.005
try: sp.auto_value(F(8, 1000)); raise AssertionError('E05: fair 0.008 must be refused')
except sp.ShareError: pass
tr=(E / 'trainer_candidate.py').read_text()
assert '<.0025 or step%100==0' in tr   # wake growth on after every Sleep
sc = (E / 'structural_candidate.py').read_text()
assert 'sleep_context_allowance_pct' in sc and 'context_lost_ids' in sc and 'answers_ok' in sc and 'improves' in sc
assert S['sleep_context_allowance_pct'] == 13 and S['sleep_loss_allowance_pct'] == 0.1 and S['sleep_margin_allowance_pct'] == 1 and S['sleep_answers_lost_max'] == 10 and S['sleep_answers_gained_min'] == 3
print('PASS seed 28: seed 27 Sleep rule (13% context, 0.1% loss, 1% margin, loss or margin improves, up to 10 lost for 3 gained), , wake growth on after Sleep,, relaxed memory test + loops 0.3, runaway cap 8 characters, balanced stop/space share')
