"""Candidate connected training controller; no live trainer imports."""
import copy
from sleep_xray import emit,active
from completion_candidate import observe,training_targets
from behavior_audit import audit
from reward_v2 import RewardV2
from pathway_attribution import attribute,intervention_gate
from reward_tags import resolve
from adam_trial import trial_update
import reward_adam
class Controller:
    def __init__(self,model,opt):
        if opt.params is not model.params:raise ValueError("optimizer ownership")
        self.model=model;self.opt=opt;self.reward=RewardV2()
    def wake(self,skill,lesson,prompt,answer,step):
        # Reward-conditioned corrective descent; inference remains unchanged.
        obs=observe(self.model,prompt)
        event=self.reward.observe(skill,lesson,obs,answer,step)
        loss,g=self.model.loss_and_grad(list(prompt)+list(training_targets(answer)),len(prompt))
        # Reward points -> Adam step-size multiplier (adam-policy.json); stored for Sleep replay.
        # Auxiliary stop timing loss on existing learned EOS outputs only.
        seq=list(prompt)+list(answer)
        rows,cache=self.model.forward(seq)
        for t in range(len(prompt)-1,len(seq)):
            b,prev,h=cache[t]; z=rows[t]
            gap=z.get(256,0.)-max(z.get(i,0.) for i in range(256))
            if t<len(seq)-1:
                pressure=2.*max(0.,gap+.05)
                if obs.terminated and len(obs.raw)<len(answer):pressure+=1.
            elif obs.raw.startswith(answer):
                pressure=-min(1.,max(0.,.05-gap))
                if obs.raw==answer and obs.terminated:pressure*=1.25
            else:continue
            for key in g:
                if not key.endswith(':256'):continue
                kind,idx,_=key.split(':')
                if kind=='o':g[key][0]+=pressure*h.get(int(idx),0.)
                elif kind=='d' and int(idx)==b:g[key][0]+=pressure
        scale=reward_adam.multiplier(event)
        self.reward.state[(skill,lesson)]["scale"]=scale
        decay=event["decay"] if event["earned"]<0 else 0.0
        rows=reward_adam.step(self.opt,g,scale,decay)
        if active():emit("reward_update",lesson=lesson,skill=skill,expected=answer.hex(),generated=obs.raw.hex(),terminated=obs.terminated,reward=event,scale=scale,loss=loss,weights=[dict(key=k,before=b.tolist(),after=self.model.params[k].tolist(),applied_scale=s.tolist(),decay=(e.tolist() if hasattr(e,"tolist") else e),gradient=g[k].tolist()) for k,(b,d,s,e) in rows.items()])
        from byte_tracking import score
        event["attempt_bytes"]=score(obs,answer)
        return event,loss
    def replay(self,skill,lesson,prompt,answer):
        # Sleep replay: same reward-scaled Adam step using the lesson's stored multiplier; no new reward event.
        loss,g=self.model.loss_and_grad(list(prompt)+list(training_targets(answer)),len(prompt))
        scale=float(self.reward.state.get((skill,lesson),{}).get("scale",1.0))
        reward_adam.step(self.opt,g,scale,0.0)
        if active():emit("reward_replay",lesson=lesson,skill=skill,scale=scale,loss=loss)
        return scale,loss
    def assess(self,items,model=None,track_bytes=False):
        m=self.model if model is None else model
        return audit(items,{k:observe(m,q) for k,(q,a,group) in items.items()},track_bytes=track_bytes)
    def correct(self,gradients,items,tags,checkpoint,step,history,behavior,cohort=None):
        if behavior not in ("runaway","context_collapse","premature_eos"):raise ValueError("unsupported diagnosis")
        metric={"runaway":"runaway","context_collapse":"collapse","premature_eos":"premature_eos"}[behavior]
        def measure(m):
            a=self.assess(items,m)
            if cohort is not None:a[metric]=self.assess(cohort,m)[metric]
            if a[metric] is None:raise ValueError("missing contrast")
            return dict(a,dead_end_rate=a[metric])
        if len(tags)!=1 or len(tags[0].keys)!=1:raise ValueError("single attributed weight")
        evidence=attribute(self.model,measure,tags[0].keys)[0]
        if not intervention_gate(history,evidence) or history[-1]["behavior"]!=behavior:return {"accepted":False,"reason":"attribution or persistence"}
        scales=resolve(tags,self.model.params,checkpoint,step)
        # Compare identical ordinary and tagged updates from the same state.
        base=measure(self.model)
        neutral=copy.deepcopy((self.model,self.opt))
        tagged=copy.deepcopy((self.model,self.opt))
        neutral[1].update(gradients,1)
        trial_update(tagged[1],gradients,1,scales)
        n=measure(neutral[0]);t=measure(tagged[0])
        accepted=(t["dead_end_rate"]<min(base["dead_end_rate"],n["dead_end_rate"]) and
          t["complete"]>=max(base["complete"],n["complete"]) and
          set(base["retained"])|set(n["retained"])<=set(t["retained"]) and
          (base["collapse"] is None or t["collapse"]<=min(base["collapse"],n["collapse"])))
        if accepted:
            def loss(model):
                return sum(model.loss_and_grad(list(q)+list(training_targets(a)),len(q))[0] for q,a,_ in items.values())/len(items)
            accepted=loss(tagged[0])<=loss(copy.deepcopy(self.model))+1e-10
        if accepted:
            for k,v in self.model.params.items():v[...] = tagged[0].params[k]
            self.opt.m=tagged[1].m;self.opt.v=tagged[1].v;self.opt.step=tagged[1].step
        return dict(accepted=accepted,baseline=base,neutral=n,tagged=t,evidence=evidence)
