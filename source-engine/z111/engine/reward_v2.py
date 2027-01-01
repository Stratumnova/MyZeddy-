"""zeddy111 training-only reward (Zed 2026-12-24). Replaces the R12-zz points/debt/streak reward.
Each position-matched character reduces correction pressure. Only an exact completed
answer receives stop credit. The Adam scale stays bounded by reward_cap_pct.
Empty or space-only answers add the steep hit on top, at most steep_hit_cap_per_set times per set; the next one
raises an intervene flag instead. No streak escalation. All numbers come from z111-settings.json."""
from dataclasses import dataclass
import json
from pathlib import Path
from behavior_audit import adapt_rate
from byte_tracking import premature_stop
SETTINGS=json.loads(Path(__file__).with_name("z111-settings.json").read_text())
def _check():
    s=SETTINGS
    lo,hi=s["reward_step_range"]
    if not (lo<=s["reward_step_pct"]<=hi and 0<s["reward_cap_pct"]<=s["reward_special_cap_pct"]<100):raise ValueError("reward settings")
    lo,hi=s["steep_hit_range"]
    if not (lo<=s["steep_hit_points"]<=hi and type(s["steep_hit_cap_per_set"]) is int and s["steep_hit_cap_per_set"]>=1):raise ValueError("steep hit settings")
_check()
STEP=float(SETTINGS["reward_step_pct"]);CAP=float(SETTINGS["reward_cap_pct"]);SPECIAL=float(SETTINGS["reward_special_cap_pct"])
STEEP=float(SETTINGS["steep_hit_points"]);STEEP_CAP=int(SETTINGS["steep_hit_cap_per_set"]);SET=int(SETTINGS["set_length"])
@dataclass(frozen=True)
class Observation:
    raw: bytes
    terminated: bool
    budget_exhausted: bool=False

def classify(obs, target):
    if not target: raise ValueError("empty target")
    if obs.terminated and obs.budget_exhausted: raise ValueError("inconsistent observation")
    if obs.terminated and obs.raw==target: return "complete"
    if premature_stop(obs, target): return "premature_eos"
    if obs.budget_exhausted: return "runaway"
    if obs.raw.startswith(target): return "overrun" if len(obs.raw)>len(target) else "unterminated"
    if obs.raw and target.startswith(obs.raw): return "partial"
    return "incorrect"

def steep(obs):
    """Empty answer (stop with nothing said) or an answer made only of spaces."""
    return (obs.terminated and not obs.raw) or (bool(obs.raw) and set(obs.raw)=={32})

def scale_of(level,special=False):
    cap=SPECIAL if special else CAP
    return 1.+max(-cap,min(cap,level*(SPECIAL/CAP if special else 1.)))/100.

class RewardV2:
    def __init__(self):
        self.state={}
        self.rates={}
        self.history={}
    def level(self,skill):
        rows=[v for (sk,_),v in self.state.items() if sk==skill]
        return max(rows,key=lambda v:v["step"])["level"] if rows else 0.
    def steep_count(self,step):
        s=(step-1)//SET
        return sum(1 for v in self.state.values() if v.get("steep") and (v["step"]-1)//SET==s)
    def observe(self,skill,lesson,obs,target,step):
        outcome=classify(obs,target)
        key=(skill,lesson)
        if key in self.state and step<self.state[key]["step"]:raise ValueError("nonmonotonic step")
        level=self.level(skill);hit=steep(obs) and outcome!="complete";intervene=False;added=0.
        from character_credit import score
        credit=score(obs,target,float(SETTINGS["stop_share"]))
        level+=-STEP if outcome=="complete" else STEP*(1.-credit)
        if outcome!="complete":
            if hit:
                if self.steep_count(step)<STEEP_CAP:added=STEEP;level+=STEEP
                else:intervene=True
        level=max(-CAP,min(CAP,level))
        r=dict(positive=100.*credit,debt=max(STEP*(1.-credit) if outcome!="complete" else 0.,level),streak=0 if outcome=="complete" else 1,
               step=step,level=level,steep=bool(hit),steep_added=added,outcome=outcome,scale=scale_of(level))
        self.state[key]=r
        h=self.history.setdefault(skill,[]);h.append(int(outcome=="complete"));del h[:-50]
        network=self.history.setdefault("__network__",[]);network.append(int(outcome=="complete"));del network[:-50]
        if step%100==0:
            for sk in self.history:
                if sk!="__network__":self.rates[sk]=adapt_rate(self.rates.get(sk,.02),network)
        return dict(outcome=outcome,earned=-level,level=level,scale=r["scale"],at_cap=abs(level)>=CAP,steep=bool(hit),
                    steep_added=added,intervene=intervene,steep_in_set=self.steep_count(step),
                    debt=r["debt"],positive=r["positive"],decay=self.rates.get(skill,.02))
