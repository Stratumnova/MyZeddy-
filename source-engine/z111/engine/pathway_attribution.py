"""Read-only counterfactual attribution on isolated model copies."""
import copy, math
def attribute(model, assess, keys, minimum_gain=.01):
    if not math.isfinite(minimum_gain) or minimum_gain<=0: raise ValueError("gain")
    baseline=assess(copy.deepcopy(model))
    rows=[]
    for key in keys:
        if key not in model.params: raise ValueError("unknown connection")
        trial=copy.deepcopy(model)
        del trial.params[key]
        result=assess(trial)
        gain=baseline["dead_end_rate"]-result["dead_end_rate"]
        lost=set(baseline["retained"])-set(result["retained"])
        rows.append(dict(key=key,gain=gain,lost=sorted(lost),candidate=gain>=minimum_gain and not lost))
    return sorted(rows,key=lambda r:(not r["candidate"],-r["gain"],r["key"]))

def intervention_gate(history, attribution, minimum_observations=3):
    # Persistent behavioral failure, not ordinary wrong answers.
    if len(history)<minimum_observations:return False
    recent=history[-minimum_observations:]
    if len({x["checkpoint"] for x in recent})!=minimum_observations:return False
    if len({x["behavior"] for x in recent})!=1:return False
    if recent[0]["behavior"] not in ("runaway","context_collapse","shortcut","interference","premature_eos"):return False
    if not all(x["confirmed"] and math.isfinite(x["rate"]) and 0<x["rate"]<=1 for x in recent):return False
    if all("step" in x for x in recent) and any(b["step"]<=a["step"] for a,b in zip(recent,recent[1:])):return False
    if any(b["rate"]<a["rate"] for a,b in zip(recent,recent[1:])):return False
    return bool(attribution["candidate"])
