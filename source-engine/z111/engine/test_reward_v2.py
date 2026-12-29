"""zeddy111 reward (Zed 2026-12-24): 1% steps, 25% cap, steep hit 1 point, 5 steep hits per set then intervene, no streak."""
from reward_v2 import RewardV2, Observation, classify, steep, scale_of, CAP, STEP, STEEP, STEEP_CAP, SPECIAL
assert (STEP, CAP, SPECIAL, STEEP, STEEP_CAP) == (1., 25., 33., 1., 5)
assert classify(Observation(b"a", True), b"a") == "complete"
assert classify(Observation(b"aaaa", False, True), b"a") == "runaway"
assert classify(Observation(b"ca", True), b"cat") == "premature_eos"
assert classify(Observation(b"ca", False), b"cat") == "partial"
assert steep(Observation(b"", True)) and steep(Observation(b"  ", True)) and not steep(Observation(b"a b", True))
r = RewardV2()
# a wrong answer moves 1%, a right one moves back 1%
e = r.observe("s", 1, Observation(b"x", True), b"a", 1); assert e["level"] == 1 and abs(e["scale"] - 1.01) < 1e-12
e = r.observe("s", 2, Observation(b"a", True), b"a", 2); assert e["level"] == 0 and e["scale"] == 1.
e = r.observe("s", 3, Observation(b"a", True), b"a", 3); assert e["level"] == -1 and abs(e["scale"] - .99) < 1e-12
# no streak escalation: 40 misses in a row reach exactly the 25% cap
for i in range(4, 44): e = r.observe("s", i, Observation(b"x", True), b"a", i)
assert e["level"] == 25 and abs(e["scale"] - 1.25) < 1e-12 and e["at_cap"]
# skills are separate
assert r.observe("t", 1, Observation(b"x", True), b"a", 44)["level"] == 1
# steep hit: wrong step + 1 point, 5 per set, then intervene flag and no more points
r = RewardV2(); lv = []
for i in range(1, 8): lv.append(r.observe("u", i, Observation(b"", True), b"a", i))
assert [x["level"] for x in lv] == [2, 4, 6, 8, 10, 11, 12]
assert [x["intervene"] for x in lv] == [False] * 5 + [True, True] and lv[4]["steep_in_set"] == 5
# space-only answer counts as steep; a new set (lesson 101) resets the count
assert r.observe("u", 101, Observation(b" ", True), b"a", 101)["steep_added"] == 1
# special cap for watch weights: same level, up to 33%
assert abs(scale_of(25, special=True) - 1.33) < 1e-12 and abs(scale_of(-25, special=True) - .67) < 1e-12 and abs(scale_of(10, special=True) - 1.132) < 1e-12
print("PASS 1% steps, +/-25% cap, no streak, per-skill levels, steep hit 1 point capped at 5 per set with intervene flag, 33% special cap")
