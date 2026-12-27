"""Reward-conditioned Adam step (R12 line, zeddy111 settings). Single source of truth: adam-policy.json.
The multiplier scales the Adam step size of the current update; Adam's moments always see the raw
gradient. Coordinates whose Adam step opposes their current gradient's descent direction are not
amplified. Used by wake and by Sleep replay (with the lesson's stored multiplier)."""
import json, math
from pathlib import Path
import numpy as np
POLICY = json.loads((Path(__file__).with_name("adam-policy.json")).read_text())
_R = POLICY["reward_lr_multiplier"]
MINIMUM = float(_R["minimum"]); MAXIMUM = float(_R["maximum"]); CAP = float(_R["displacement_cap_per_coordinate"])
import reward_v2
if abs(MINIMUM - (1 - reward_v2.SPECIAL/100)) > 1e-9 or abs(MAXIMUM - (1 + reward_v2.SPECIAL/100)) > 1e-9: raise ValueError("reward multiplier policy")
WATCH = frozenset(reward_v2.SETTINGS["watch_keys"])

def multiplier(event):
    """zeddy111: the reward level already set the lesson's step size (1 + level/100, capped at +/-25%)."""
    s = float(event["scale"])
    if not math.isfinite(s) or not 1 - reward_v2.CAP/100 - 1e-12 <= s <= 1 + reward_v2.CAP/100 + 1e-12: raise ValueError("multiplier range")
    return s

def special(scale):
    """Same reward level, special cap (33%) for owner-listed watch weights."""
    return reward_v2.scale_of((scale - 1.) * 100., special=True)

def step(opt, g, scale, decay=0.0):
    """One Adam update with the reward multiplier applied to its step size. Returns per-key records."""
    if not MINIMUM - 1e-9 <= scale <= MAXIMUM + 1e-9: raise ValueError("multiplier range")
    b = POLICY["adam_base"]
    if (opt.lr, opt.max_norm, opt.total_steps) != (b["lr"], b["gradient_clip_norm"], b["cosine_period_updates"]): raise ValueError("Adam settings differ from adam-policy.json")
    before = {k: v.copy() for k, v in opt.params.items()}
    opt.update(g, 1)
    out = {}
    for k, v in opt.params.items():
        delta = v - before[k]
        agrees = (delta * g[k]) < 0          # step goes the current descent direction
        s = np.where(agrees, special(scale) if k in WATCH else scale, 1.0)
        eligible = (before[k] * g[k] > 0) & (before[k] * delta < 0)
        extra = np.where(eligible, np.sign(before[k]) * np.minimum(np.abs(before[k]) * (1 - np.exp(-decay)), np.abs(delta)), 0.) if decay > 0 else 0.
        v[...] = before[k] + np.clip(delta * s - extra, -CAP, CAP)
        out[k] = (before[k], delta, s, extra)
    return out
