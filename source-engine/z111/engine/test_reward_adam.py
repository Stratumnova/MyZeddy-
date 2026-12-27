import copy, json
import numpy as np
import reward_adam
from connected_governance import Controller
from engine_candidate import CompletionBranch
from src.core.raw_checkpoint import GenericAdam
from sleep_connected import sleep
# 1 zeddy111: the multiplier is the reward level's scale, within +/-25%; the policy file says 0.67..1.33 (special cap)
assert (reward_adam.MINIMUM, reward_adam.MAXIMUM) == (0.67, 1.33)
assert reward_adam.multiplier(dict(scale=1.25)) == 1.25 and reward_adam.multiplier(dict(scale=.75)) == .75
for bad in (1.26, .74, 3.0):
    try: reward_adam.multiplier(dict(scale=bad))
    except ValueError: pass
    else: raise AssertionError(bad)
assert abs(reward_adam.special(1.25) - 1.33) < 1e-12 and abs(reward_adam.special(.75) - .67) < 1e-12
# 2 Adam moments see the raw gradient; only agreeing coordinates are amplified
m = CompletionBranch(); o = GenericAdam(m.params, 1200)
m.grow([97, 98, 256], 1, o, np.random.default_rng(52), limit=1)
_, g = m.loss_and_grad([97, 98, 256], 1)
ref = copy.deepcopy((m, o)); ref[1].update(g, 1)
rows = reward_adam.step(o, g, 1.25)
for k in m.params:
    assert np.array_equal(o.m[k], ref[1].m[k]) and np.array_equal(o.v[k], ref[1].v[k])
    b, d, s, _ = rows[k]
    exp = b + np.clip(d * np.where(d * g[k] < 0, 1.25, 1.0), -.015, .015)
    assert np.allclose(m.params[k], exp)
# opposing coordinate is NOT amplified
o2 = copy.deepcopy(o); key = next(iter(o2.params)); o2.m[key][...] = 50.0  # momentum forced against
g2 = {k: np.zeros_like(v) for k, v in o2.params.items()}; g2[key][...] = -1e-6
before = o2.params[key].copy(); r2 = reward_adam.step(o2, g2, 1.25)
assert np.all(r2[key][2] == 1.0), "opposing momentum must not be amplified"
# 2b a watch weight gets the special cap at the same level
o3 = copy.deepcopy(ref[1]); k3 = next(iter(o3.params)); reward_adam.WATCH = frozenset([k3])
r3 = reward_adam.step(o3, g, 1.25); reward_adam.WATCH = frozenset()
assert np.all((r3[k3][2] == 1.33) | (r3[k3][2] == 1.0))
# 3 wrong Adam settings fail closed
bad = copy.deepcopy(o); bad.lr = .003
try: reward_adam.step(bad, g, 1.0)
except ValueError: pass
else: raise AssertionError("policy mismatch accepted")
# 4 wake stores the multiplier; replay uses it and records no reward event
m = CompletionBranch(); o = GenericAdam(m.params, 1200); c = Controller(m, o)
m.grow([97, 98, 256], 1, o, np.random.default_rng(52), limit=1)
event, _ = c.wake("letter", 1, b"a", b"b", 1)
assert c.reward.state[("letter", 1)]["scale"] == reward_adam.multiplier(event)
snap = json.dumps({str(k): v for k, v in c.reward.state.items()}, sort_keys=True); hist = json.dumps(c.reward.history, sort_keys=True)
scale, _ = c.replay("letter", 1, b"a", b"b")
assert scale == reward_adam.multiplier(event)
assert json.dumps({str(k): v for k, v in c.reward.state.items()}, sort_keys=True) == snap and json.dumps(c.reward.history, sort_keys=True) == hist
# 5 Sleep with skills uses replay: reward state unchanged by the sleep trial
items = {1: (b"a", b"b", None)}
r = sleep(c, items, [1], lambda *a: True, 0, skills={1: "letter"}, wake=2)
assert json.dumps(c.reward.history, sort_keys=True) == hist
print("PASS zeddy111 multiplier range, special cap for watch weights, raw-gradient moments, opposing momentum 1x, settings lock, stored wake multiplier, replay and Sleep record no reward events")
