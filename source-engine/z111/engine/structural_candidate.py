"""Training-only transactional structural pressure; never imported by inference."""
from sleep_xray import emit
import copy
import math
import numpy as np

def reorganize(m,opt,meta,seqs,seen,audit,authorize,wake,protection=50,reward_controller=None,skills=None):
    ids=sorted(seen)
    if not ids:return {'accepted':False,'reason':'empty history','added':[]}
    def snapshot():
        return ({k:v.copy() for k,v in m.params.items()},copy.deepcopy(opt.m),copy.deepcopy(opt.v),m.width,opt.step,m.peak_train_sat,m.peak_exam_sat,copy.deepcopy(meta),m.sat_counts,copy.deepcopy(reward_controller.reward) if reward_controller is not None else None)
    def restore(s):
        p,om,ov,w,step,ts,es,md,sat,reward=s
        if reward_controller is not None:reward_controller.reward=reward
        m.params.clear();m.params.update(p);opt.m=om;opt.v=ov;m.width=w;opt.step=step
        m.peak_train_sat=ts;m.peak_exam_sat=es;m.sat_counts=sat;registries={k:v for k,v in meta.items() if isinstance(v,dict)}
        meta.clear();meta.update(md)
        for k,v in registries.items():
            if k in md:v.clear();v.update(md[k]);meta[k]=v
    def measure():
        correct=set();loss=0.;margin=0.;context=0;use=0.;ctx=set()
        edges=m.edges()
        for i in ids:
            s,p=seqs[i];c,ma,_=audit(m,s,p)
            if c:correct.add(i)
            loss+=m.loss_and_grad(s,p)[0];margin+=ma
            h={};z={}
            for b in s[:p]:h,z=m.tick(b,h,edges)
            _,last=m.tick(s[p-1],{},edges)
            target=s[p]
            def gap(v):return v.get(target,0.)-max(v.get(k,0.) for k in range(257) if k!=target)
            delta=gap(z)-gap(last);use+=delta
            context+=int(delta>1e-9)
            if delta>1e-9:ctx.add(i)
        return correct,loss/len(ids),margin,context,use,ctx  # seed 27: ctx = the lessons memory helps (for the context-lesson log)
    base=measure();debt=meta.setdefault('structural_debt',{})
    births=meta.get('reward_births',{})
    # Counterfactual ownership: assess direct edges and nonrecurrent output edges.
    recurrent={int(k.split(':')[2]) for k in m.params if k.startswith('r:')}
    candidates=[k for k in m.params if k.startswith('d:') or (k.startswith('o:') and int(k.split(':')[1]) not in recurrent)]
    from maintenance_candidate import birth_protected
    young=birth_protected(meta)  # Zed 2026-12-24: two accepted Sleeps after birth, not 50 lessons ('protection' is no longer used)
    candidates=[k for k in candidates if k not in young]
    for k in candidates:
        emit("structural_attribution",pathway=k)
        v=m.params[k].copy();m.params[k][:]=0.;trial=measure();m.params[k][:]=v
        lost=len(base[0]-trial[0]);interference=max(0.,trial[4]-base[4])
        debt[k]=max(0.,debt.get(k,0.)+1.+interference-lost*.25)
    original=snapshot();chosen=sorted(candidates,key=lambda k:debt[k],reverse=True)[:8]
    # Same-ending contrasts from presented lessons only; no exam leakage.
    groups={}
    for i in ids:
        s,p=seqs[i];groups.setdefault(s[p-1],[]).append(i)
    def ownership_priority(i):
        seq,p=seqs[i]
        _,g=m.loss_and_grad(seq,p)
        return sum(abs(float(g[k][0]))*debt[k] for k in chosen if k in g)
    replay=[]
    for group in sorted(groups.values(),key=len,reverse=True):
        answers=set()
        for i in sorted(group,key=lambda i:(ownership_priority(i),m.loss_and_grad(*seqs[i])[0]),reverse=True):
            s,p=seqs[i];a=tuple(s[p:])
            if a not in answers:replay.append(i);answers.add(a)
            if len(answers)>=8:break
        if len(replay)>=16:break
    replay=sorted(replay,key=ownership_priority,reverse=True)[:16];attempts=[];initial=set(m.params)
    for level in range(1,6):
        emit("structural_level",level=level,replay=replay)
        restore(copy.deepcopy(original));added=[]
        try:
            # Seed complete trainable temporal paths, including dormant input states.
            if level>=2:
                # Contrastive byte evidence across the entire observed prompt.
                # Separate identities first; share only identical signed evidence.
                from collections import Counter
                profiles={}
                for i in replay:
                    seq,p=seqs[i];target=seq[p]
                    profiles.setdefault(target,[]).append(Counter(seq[:p-1]))
                proposals={};channels={}
                for target,counts in sorted(profiles.items()):
                    positive=Counter()
                    negative=Counter()
                    for c in counts:positive.update(c)
                    for other,rows in profiles.items():
                        if other!=target:
                            for c in rows:negative.update(c)
                    nneg=sum(len(rows) for other,rows in profiles.items() if other!=target)
                    evidence=[(positive[b]/len(counts)-negative[b]/max(1,nneg),b) for b in set(positive)|set(negative)]
                    evidence=sorted(evidence,key=lambda x:(-abs(x[0]),x[1]))[:level+1]
                    signature=tuple(sorted((b,round(v,8)) for v,b in evidence if abs(v)>1e-8))
                    if not signature:continue
                    j=channels.get(signature,m.width+len(channels))
                    new=signature not in channels
                    trial={f'o:{j}:{target}':.08}
                    if new:
                        trial.update({f'i:{b}:{j}':.12*max(-1.,min(1.,v)) for b,v in signature})
                        trial[f'r:{j}:{j}']=.3  # seed 26 (Zed 2026-12-25): memory self-loops start at 0.3 (was .85)
                    channels[signature]=j;proposals.update(trial)
                for k,v in proposals.items():
                    m.params[k]=np.array([v]);opt.m[k]=np.zeros(1);opt.v[k]=np.zeros(1);added.append(k)
                m.width+=len(channels)
            # Stage replacement paths at zero output gain; transfer only when
            # every previously correct lesson survives the actual forward pass.
            proposed={k:m.params[k].copy() for k in added if k.startswith('o:')}
            for k in proposed:m.params[k][:]=0.
            def retained():
                return all(audit(m,*seqs[i])[0] for i in base[0])
            def guarded(change):
                before=snapshot()
                change()
                if retained():return True
                restore(before);return False
            emit("structural_proposals",level=level,added=added)
            transfers=0;blocked=0
            for fraction in (.125,.25,.5,1.):
                def activate():
                    for k,v in proposed.items():m.params[k][:]=v*fraction
                if guarded(activate):transfers+=1
                else:blocked+=1
            opt.step+=meta.get('sleep_updates',0)
            updates=0
            # Rehearse protected examples alongside contrastive examples.
            training=list(dict.fromkeys(replay+sorted(base[0])))
            for _ in range(level*2):
                for i in training:
                    emit("structural_replay",level=level,lesson=i)
                    _,g=m.loss_and_grad(*seqs[i])
                    def rehearse():
                        if reward_controller is not None and skills is not None:
                            seq,p=seqs[i];reward_controller.replay(skills[i],i,bytes(seq[:p]),bytes(seq[p:-1]))
                        else:opt.update(g,1)
                    if guarded(rehearse):updates+=1
                    else:blocked+=1
            opt.step=original[4]
            trial=measure()
            recurrent_weights={k:v.copy() for k,v in m.params.items() if k.startswith('r:')}
            for k in recurrent_weights:m.params[k][:]=0.
            ablated=measure()
            for k,v in recurrent_weights.items():m.params[k][:]=v
            recurrent_gain=trial[4]-ablated[4]
            # seed 27 keep rule (Zed 2026-12-25), every number a setting in z111-settings.json:
            # context count may drop up to sleep_context_allowance_pct; loss may rise up to sleep_loss_allowance_pct;
            # context margin (use) may drop up to sleep_margin_allowance_pct; loss OR margin must improve;
            # right answers: none lost, or up to sleep_answers_lost_max lost when at least sleep_answers_gained_min are gained.
            import json as _j, pathlib as _pl
            _S=_j.loads((_pl.Path(__file__).resolve().parent/'z111-settings.json').read_text())
            _lost=base[0]-trial[0];_gained=trial[0]-base[0]
            answers_ok=not _lost or (len(_lost)<=_S['sleep_answers_lost_max'] and len(_gained)>=_S['sleep_answers_gained_min'])
            context_ok=trial[3]>=base[3]*(1-_S['sleep_context_allowance_pct']/100)-1e-9
            loss_ok=trial[1]<=base[1]*(1+_S['sleep_loss_allowance_pct']/100)+1e-10
            margin_ok=trial[4]>=base[4]-abs(base[4])*_S['sleep_margin_allowance_pct']/100-1e-10
            improves=trial[1]<base[1]-1e-12 or trial[4]>base[4]+1e-12
            keep=level>=2 and answers_ok and context_ok and loss_ok and margin_ok and improves
            attempts.append(dict(level=level,accepted=bool(keep),loss=trial[1],correct=len(trial[0]),context=trial[3],context_margin=trial[4],recurrent_gain=recurrent_gain,added=len(added),lost_ids=sorted(base[0]-trial[0]),gained_ids=sorted(trial[0]-base[0]),transfers=transfers,blocked=blocked,context_lost_ids=sorted(base[5]-trial[5]),context_gained_ids=sorted(trial[5]-base[5]),checks=dict(answers=bool(answers_ok),context=bool(context_ok),loss=bool(loss_ok),margin=bool(margin_ok),improves=bool(improves))))
            attempts[-1].update(checks=dict(level_2_plus=level>=2,answers=bool(answers_ok),context=bool(context_ok),loss=bool(loss_ok),margin=bool(margin_ok),improves=bool(improves)),
                                inner_guard=dict(transfers=transfers,blocked=blocked))  # Zeddybase B01: log only; decides nothing
            emit("structural_decision",level=level,result=attempts[-1])
            if keep:
                def reset_trial():
                    pending=snapshot()
                    policy=copy.deepcopy(meta.get('growth_policy',{}))
                    restore(copy.deepcopy(original))
                    meta['growth_policy'].clear();meta['growth_policy'].update(policy)
                    def undo():
                        policy=copy.deepcopy(meta['growth_policy'])
                        restore(pending)
                        meta['growth_policy'].clear();meta['growth_policy'].update(policy)
                    return undo
                if authorize(len(initial),len(added),'structural_sleep',reset_trial):
                    return reorganize(m,opt,meta,seqs,seen,audit,authorize,wake,protection,reward_controller,skills)
                meta['sleep_updates']=meta.get('sleep_updates',0)+updates
                return dict(accepted=True,added=added,attempts=attempts,baseline=[len(base[0]),*base[1:5]],debt_count=len(debt),ownership_selected=chosen,ownership_replay=replay)
        except Exception:
            restore(copy.deepcopy(original));raise
    restore(original)
    return dict(accepted=False,added=[],attempts=attempts,baseline=[len(base[0]),*base[1:5]],debt_count=len(debt),ownership_selected=chosen,ownership_replay=replay)
