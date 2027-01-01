"""Combined ordinary/structural Sleep on isolated copies."""
import copy,hashlib,json
from connected_governance import Controller
from sleep_connected import sleep
from structural_candidate import reorganize
from regulated_growth_candidate import GrowthAudit
from completion_candidate import training_targets
from byte_tracking import premature_stop, STOP_METRIC_VERSION
def anchor(m,o,step):
    state=dict(step=step,width=m.width,clock=o.step,params={k:v.tolist() for k,v in m.params.items()},moments={k:v.tolist() for k,v in o.m.items()},variance={k:v.tolist() for k,v in o.v.items()})
    return hashlib.sha256(json.dumps(state,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
from sleep_xray import scope,emit
def cycle(c,items,recent,meta,wake,authorize,correction=None,skills=None,automatic=False):
    with scope(wake):
        emit("cycle_start",weights=len(c.model.params),lessons=len(items))
        try:
            result=_cycle(c,items,recent,meta,wake,authorize,correction,skills,automatic)
            emit("cycle_end",status="accepted" if result["accepted"] else "rolled_back",result=result)
            return result
        except Exception as e:
            emit("cycle_error",error=str(e));raise
def _cycle(c,items,recent,meta,wake,authorize,correction=None,skills=None,automatic=False):
    m,o=c.model,c.opt
    tm,to=copy.deepcopy((m,o));tc=Controller(tm,to);tc.reward=copy.deepcopy(c.reward);md=copy.deepcopy(meta)
    initial=set(tm.params);before={k:float(v[0]) for k,v in m.params.items()}
    baseline=c.assess(items)
    def mean_loss(model):
        return sum(model.loss_and_grad(list(q)+list(training_targets(a)),len(q))[0] for q,a,_ in items.values())/len(items)
    baseline_loss=mean_loss(copy.deepcopy(m))
    def budget(n,a,source):return n+a-len(initial)<=500
    import sleep_policy as rules
    allowance=rules.last_gain(meta,{i:(q,a) for i,(q,a,_) in items.items()},wake)
    ordinary=sleep(tc,items,recent,budget,md.get("sleep_updates",0),skills=skills,wake=wake,allowance=allowance)
    md["sleep_updates"]=ordinary["sleep_updates"]
    births=md.setdefault("reward_births",{});bsl=md.setdefault("birth_sleeps",{})
    for k in set(tm.params)-initial:births[k]=wake;bsl[k]=md.get("sleep_cycles",0)+1  # its birth Sleep does not count
    seqs={k:(list(q)+list(training_targets(a)),len(q)) for k,(q,a,_) in items.items()}
    def gate(n,a,source,reset):
        if not budget(n,a,source):raise PermissionError("structural expansion cap")
        return False
    emit("ordinary_result",result=ordinary)
    emit("structural_start")
    structural=reorganize(tm,to,md,seqs,set(items),GrowthAudit().audit,gate,wake,reward_controller=tc,skills=skills)
    for k in set(tm.params)-initial:births[k]=wake;bsl[k]=md.get("sleep_cycles",0)+1
    emit("structural_result",result=structural)
    rehab=None
    if automatic and correction is None:
        emit("rehabilitation_scan")
        correction=automatic_correction(tc,items,md,wake,committed=c)
    if correction is not None:
        emit("rehabilitation_trial",behavior=correction.get("behavior"),tags=[str(t) for t in correction.get("tags",[])])
        actual=anchor(tm,to,wake)
        if correction["checkpoint"]!=actual:raise ValueError("post-Sleep state mismatch")
        offset=md["sleep_updates"]
        to.step+=offset
        try:rehab=tc.correct(correction["gradients"],items,correction["tags"],actual,wake,correction["history"],correction["behavior"],cohort=correction.get("cohort"))
        finally:to.step-=offset
        if rehab["accepted"]:md["sleep_updates"]+=1;to.step-=1
        from dataclasses import asdict
        md.setdefault("rehabilitation",[]).append(dict(step=wake,tag=asdict(correction["tags"][0]),result=rehab))
    added=set(tm.params)-initial
    accepted=bool(ordinary["accepted"] or structural["accepted"] or (rehab and rehab["accepted"]))
    final=tc.assess(items)
    final_loss=mean_loss(tm)
    import sleep_policy as rules
    keys=rules.pairs(seqs)
    exchange=rules.trade(keys,baseline["retained"],final["retained"],len(initial),allowance,rules.profile(m,keys),rules.profile(tm,keys))
    retention_ok=exchange['ok'] and final_loss<=baseline_loss+1e-10
    accepted=accepted and retention_ok
    stage_accepted=bool(ordinary["accepted"] or structural["accepted"] or (rehab and rehab["accepted"]))
    if accepted and added:accepted=bool(authorize(len(initial),len(added),"combined_sleep"))
    # Zeddybase B01: record every stage's decision and why the Sleep was kept or rolled back. Read-only on m and tm.
    lost=sorted(set(baseline["retained"])-set(final["retained"]));gained=sorted(set(final["retained"])-set(baseline["retained"]))
    import sleep_diagnostics
    refused=None if accepted else ("no stage accepted a change" if not stage_accepted else "final check: right answers lost" if not exchange["ok"] else "final check: loss rose" if final_loss>baseline_loss+1e-10 else "growth authorization refused")
    decision=dict(trade=exchange,ordinary=bool(ordinary["accepted"]),structural=bool(structural["accepted"]),rehabilitation=bool(rehab and rehab["accepted"]),
                  final_retention_ok=bool(retention_ok),final_loss_rise=final_loss-baseline_loss,lost_lessons=lost,gained_lessons=gained,
                  committed=bool(accepted),refused_by=refused,retention_kind="autonomous exact answer + learned stop",
                  status="committed" if accepted else "trial rolled back (diagnostic record only; no learning state kept)",
                  baseline_retained=len(baseline["retained"]),final_retained=len(final["retained"]),
                  positions=sleep_diagnostics.report(m,tm,items,lost+gained,limit=None))  # B2-R4: every lost/gained lesson, no cap
    emit("sleep_decision",decision=decision)
    if accepted:
        m.params.clear();m.params.update(tm.params);m.width=tm.width
        m.peak_train_sat=tm.peak_train_sat;m.peak_exam_sat=tm.peak_exam_sat;m.sat_counts=tm.sat_counts
        o.m=to.m;o.v=to.v;o.step=to.step;c.reward=tc.reward
        if "growth_policy" in meta:md["growth_policy"]=copy.deepcopy(meta["growth_policy"])
        # Zed 2026-12-24: count only accepted Sleeps; record which existing weights this Sleep actually changed
        md["sleep_cycles"]=md.get("sleep_cycles",0)+1;part=md.setdefault("sleep_participation",{})
        for k,v in tm.params.items():
            if k in before and abs(float(v[0])-before[k])>=1e-4:part[k]=part.get(k,0)+1
        meta.clear();meta.update(md)
    if automatic and not accepted:
        meta["intervention_history"]=md.get("intervention_history",[])
        meta["intervention_cohorts"]=md.get("intervention_cohorts",{})
        if rehab is not None:
            meta.setdefault("rehabilitation",[]).append(dict(step=wake,committed=False,tag=md["rehabilitation"][-1]["tag"],result=rehab))
    return dict(accepted=accepted,retention_ok=retention_ok,baseline_loss=baseline_loss,final_loss=final_loss,ordinary=ordinary,structural=structural,rehabilitation=rehab,trial_anchor=anchor(tm,to,wake),decision=decision)

def automatic_correction(c,items,meta,step,committed=None):
    from pathway_attribution import attribute,intervention_gate
    from reward_tags import RewardTag
    from completion_candidate import observe
    import numpy as np
    actual=anchor(c.model,c.opt,step)
    # Observe the actual waking state, not a speculative Sleep trial.
    observed=c if committed is None else committed
    cohorts=meta.setdefault("intervention_cohorts",{})
    groups={}
    for k,(q,a,g) in items.items():
        if g is not None:groups.setdefault(g,[]).append(k)
    pairs=[ks for ks in groups.values() if len(ks)==2 and items[ks[0]][0][-1:]==items[ks[1]][0][-1:] and items[ks[0]][1]!=items[ks[1]][1]]
    cohorts.setdefault("runaway",sorted(items))
    cohorts.setdefault("premature_eos",sorted(items))
    if pairs:cohorts.setdefault("context_collapse",sorted(k for ks in pairs for k in ks))
    history=meta.setdefault("intervention_history",[])
    if not any(x.get("behavior")=="premature_eos" and x.get("metric_version")==STOP_METRIC_VERSION for x in history):
        cohorts["premature_eos"]=sorted(items)  # new metric, fresh fixed cohort including vocabulary lessons
    observation_anchor=anchor(observed.model,observed.opt,step)
    def population(behavior):
        ids=cohorts.get(behavior,[])
        return {k:(items[k][0],items[k][1],items[k][2] if behavior=="context_collapse" else None) for k in ids}
    for behavior,metric in (("premature_eos","premature_eos"),("runaway","runaway"),("context_collapse","collapse")):
        cohort=population(behavior)
        if not cohort:continue
        rate=observed.assess(cohort)[metric]
        if rate is None:continue
        history.append(dict(checkpoint=observation_anchor,step=step,behavior=behavior,rate=rate,confirmed=rate>0,**({"metric_version":STOP_METRIC_VERSION} if behavior=="premature_eos" else {})))
    for behavior,metric in (("premature_eos","premature_eos"),("runaway","runaway"),("context_collapse","collapse")):
        h=[x for x in history if x["behavior"]==behavior and (behavior!="premature_eos" or x.get("metric_version")==STOP_METRIC_VERSION)]
        if not intervention_gate(h,{"candidate":True}):continue
        cohort=population(behavior)
        if not cohort:continue
        def measure(m):
            a=c.assess(cohort,m)
            return dict(a,dead_end_rate=a[metric])
        if c.assess(cohort)[metric] is None:continue
        # Existing attribution, restricted to connections with recorded debt-bearing failures.
        bad=debt_failures(c,cohort,metric)
        if not bad:continue
        gradients={k:np.zeros_like(v) for k,v in c.model.params.items()}
        for k in bad:
            q,a,_=items[k];_,g=c.model.loss_and_grad(list(q)+list(training_targets(a)),len(q))
            for key in gradients:gradients[key]+=g[key]/len(bad)
        candidates=attribute(c.model,measure,[k for k,v in gradients.items() if np.any(v)])
        for row in candidates:
            if row["candidate"]:
                tag=RewardTag(f"auto-{step}-{behavior}",(row["key"],),2.,behavior,actual,step+1)
                return dict(checkpoint=actual,gradients=gradients,tags=[tag],history=h,behavior=behavior,cohort=cohort)
    return None


def debt_failures(c,cohort,metric):
    from completion_candidate import observe
    groups={}
    for k,(q,a,g) in cohort.items():
        if g is not None:groups.setdefault(g,[]).append(k)
    pairs=[ks for ks in groups.values() if len(ks)==2 and cohort[ks[0]][0][-1:]==cohort[ks[1]][0][-1:] and cohort[ks[0]][1]!=cohort[ks[1]][1]]
    observations={k:observe(c.model,q) for k,(q,a,g) in cohort.items()}
    collapsed=set()
    if metric=="collapse":
        for ks in pairs:
            if all(k in cohort for k in ks) and observations[ks[0]].raw==observations[ks[1]].raw:collapsed.update(ks)
    bad=[k for k in cohort if any(lesson==k and v["debt"]>0 for (_,lesson),v in c.reward.state.items()) and (observations[k].budget_exhausted if metric=="runaway" else premature_stop(observations[k], cohort[k][1]) if metric=="premature_eos" else k in collapsed)]
    return bad
