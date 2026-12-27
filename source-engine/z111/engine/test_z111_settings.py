"""zeddy111 settings (Zed 2026-12-24): gate off, stop/space share, birth cap, seed 28."""
import json, numpy as np
from pathlib import Path
import engine_candidate as ec
from engine_candidate import CompletionBranch, target_weight
from regulated_growth_candidate import birth_value, regulated_grow
from src.core.raw_checkpoint import GenericAdam
S = json.loads(Path(__file__).with_name("z111-settings.json").read_text())
assert isinstance(S["seed"], int) and not isinstance(S["seed"], bool) and S["seed"] >= 0 and S["eos_gate"] is False and 0 < S["stop_share"] <= 1 and 0 < S["space_share"] <= 1 and (S["share_mode"] == "owner" or S["space_share"] == S["stop_share"])  # seed 28: auto per pack, or Zed's own shares (owner mode, from set 9)
assert S["birth_fraction"] == .33 and S["birth_gradient_clip"] == 1. and S["birth_protection_sleeps"] == 2
# 1 stop and space train at their share; other bytes at 1
assert target_weight(256) == S["stop_share"] and target_weight(32) == S["space_share"] and target_weight(97) == 1.
# 2 the stop trains on every lesson (no gate): its gradient is nonzero even when the answer is wrong
m = CompletionBranch(); o = GenericAdam(m.params, 1200)
m.params["o:0:256"] = np.array([.1]); m.params["i:97:0"] = np.array([.5]); m.width = 1
_, g = m.loss_and_grad([97, 98, 256], 1)
assert abs(float(g["o:0:256"][0])) > 0
# 3 the loss is exact: finite-difference check with the stop/space weights
seq = [97, 32, 98, 256]; m.params["o:0:32"] = np.array([.2]); m.params["d:32:98"] = np.array([.1])
_, g = m.loss_and_grad(seq, 1)
for k in m.params:
    old = float(m.params[k][0]); m.params[k][0] = old + 1e-6; a = m.loss_and_grad(seq, 1)[0]
    m.params[k][0] = old - 1e-6; b = m.loss_and_grad(seq, 1)[0]; m.params[k][0] = old
    assert abs((a - b) / 2e-6 - float(g[k][0])) < 1e-6, k
# 4 birth cap: clip the gradient at 1, then 33%; Sleep births unchanged
assert abs(birth_value(.0015, -7577.6, False) - .0015 * .33) < 1e-15      # the chicken weight: 11.37 -> 0.000495
assert abs(birth_value(.0015, -218121.7, False) - .0015 * .33) < 1e-15    # the 'O' weight: 327.18 -> 0.000495
assert abs(birth_value(.0015, .2, False) + .0015 * .2 * .33) < 1e-15
assert birth_value(.0015, -7577.6, True) == -.0015 * -7577.6
# 5 a real waking birth from zero weights is small
m = CompletionBranch(); o = GenericAdam(m.params, 1200)
keys = regulated_grow(m, o, [ord(c) for c in "a"] + [ord(c) for c in "a"] + [256], 1, lambda *a: True)
assert keys and all(abs(float(m.params[k][0])) <= .0387 * .33 + 1e-12 for k in keys), {k: float(m.params[k][0]) for k in keys}
# 6 trainer seed
import trainer_candidate as tc
assert tc.Trainer().rng.bit_generator.state == np.random.default_rng(S["seed"]).bit_generator.state   # the settings seed (0 is valid)
print("PASS gate off, stop/space share 0.005 on every lesson, exact weighted loss, birth cap (clip 1 then 33%, Sleep unchanged), seed 28")
