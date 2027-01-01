"""Isolated regulated growth adapter. No live globals."""
import collections,math,json
from pathlib import Path
import numpy as np
from engine_candidate import target_weight
SETTINGS=json.loads(Path(__file__).with_name("z111-settings.json").read_text())
CLIP=float(SETTINGS["birth_gradient_clip"]);FRACTION=float(SETTINGS["birth_fraction"])
if not (0<CLIP<=1 and 0<FRACTION<=1):raise ValueError("birth settings")
def birth_value(lr,v,sleep):
    """zeddy111 (Zed 2026-12-24): a weight born awake starts at 33% of a clipped learning step. Sleep births unchanged."""
    return -lr*v if sleep else -lr*max(-CLIP,min(CLIP,v))*FRACTION
from completion_candidate import observe
class GrowthAudit:
    def audit(self,m,s,p):
        obs=observe(m,bytes(s[:p]))
        target=bytes(s[p:-1])
        edges=m.edges();h={};z={}
        for b in s[:p]:h,z=m.tick(b,h,edges)
        margin=0.;exact=0
        for b in s[p:]:
            margin+=z.get(b,0.)-max(z.get(k,0.) for k in range(257) if k!=b)
            k=max(range(257),key=lambda k:z.get(k,0.))
            exact+=int(k==b)
            if k==256:break
            h,z=m.tick(k,h,edges)
        return (int(obs.terminated and obs.raw==target),margin/len(s[p:]),exact/len(s[p:]))
    
def regulated_grow(model,optimizer,sequence,prompt_len,authorize,paired_trial_scale=1.,contrast=None,seqs=None,sleep=False,eos_only=False):
    m=model;opt=optimizer;reward=GrowthAudit();cfg={"paired_trial_scale":paired_trial_scale}
    authorize_original=authorize
    def gate(n,added,source):
        if added>500 or not authorize_original(n,added,source):raise PermissionError("growth not authorized")
        return False
    authorize=gate
    def grow(s,p,sleep=False,contrast=None):
     loss,_,cand,res=m.loss_and_grad(s,p,True)
     rows,cache=m.forward(s);edges=m.edges();outs=collections.defaultdict(list)
     for _,kind,idx,w in edges:
      if kind=='o':outs[idx[0]].append((idx[1],w))
     extra=collections.defaultdict(float);future={};from character_credit import weights
     credit=weights(s,p,target_weight(256),target_weight(32));n=sum(credit)
     for t in reversed(range(len(s)-1)):
      b,prev,h=cache[t];dh=dict(future);future={}
      if p-1<=t<len(s)-1:
       base,pr,_=m.prob(rows[t]);target=s[t+1]
       tw=credit[t-p+1]
       for j,oo in outs.items():dh[j]=dh.get(j,0.)+sum(tw*w*(pr.get(k,base)-(k==target))/n for k,w in oo)
      for j,v in dh.items():
       v*=1-h.get(j,0.)**2;extra[f'i:{b}:{j}']+=v
       for k,x in prev.items():extra[f'r:{k}:{j}']+=x*v
      for _,kind,idx,w in edges:
       if kind=='r':future[idx[0]]=future.get(idx[0],0.)+w*dh.get(idx[1],0.)*(1-h.get(idx[1],0.)**2)
     cand.update(extra)
     pp=[([(k,birth_value(opt.lr,v,sleep))],1.) for k,v in cand.items() if k not in m.params and abs(v)>1e-12]
     pp.sort(key=lambda x:abs(x[0][0][1]),reverse=True);groups={f:[x for x in pp if x[0][0][0].startswith(f+":")] for f in "dior"}
     # Reserve one input trial for a previously unrepresented observed byte.
     missing=[x for x in groups["i"] if not any(k.startswith("i:"+x[0][0][0].split(":")[1]+":") for k in m.params)]
     pp=[x for f in "dor" for x in groups[f][:2]]+groups["i"][:1]+(missing[:1] or groups["i"][1:2])
     if res:
      e,b,t=max(res);j=m.width;v=(math.sqrt(opt.lr*e) if sleep else math.sqrt(opt.lr*min(e,CLIP))*FRACTION)*cfg["paired_trial_scale"]
      count=sum(1 for k in m.params if k.startswith(f'i:{b}:') and f'o:{k.split(":")[2]}:{t}' in m.params)
      if not count:pp.append(([(f'i:{b}:{j}',v),(f'o:{j}:{t}',v)],1.))
     if eos_only:
      pp=[x for f in "do" for x in [v for v in groups[f] if v[0][0][0].endswith(":256")][:2]]
     if contrast is not None:
      pp=[x for x in pp if x[0][0][0].startswith('r:')]
      def joint():return float(np.mean([m.loss_and_grad(*seqs[i])[0] for i in contrast]))
      loss=joint()
     def quality():
      ids=[seqs[i] for i in contrast] if contrast is not None else [(s,p)]
      a=[reward.audit(m,x,y) for x,y in ids]
      # Growth credit is separate from answer reward: every target byte contributes.
      # Keep free-running correctness first, then full-target loss, then margin/exact.
      target_loss=sum(m.loss_and_grad(x,y)[0] for x,y in ids)
      return (sum(r[0] for r in a),-target_loss,sum(r[1] for r in a),sum(r[2] for r in a))
     baseline_quality=quality()
     if not sleep and baseline_quality[0]:return []
     best=[];gain=(0,0.,0.,0)
     for proposal,penalty in pp:
      for k,v in proposal:m.params[k]=np.array([v])
      trial=quality()
      improvement=tuple(a-b for a,b in zip(trial,baseline_quality))
      for k,v in proposal:del m.params[k]
      if improvement>gain:best=proposal;gain=improvement
     if best and authorize(len(m.params),len(best),"ordinary_sleep" if sleep else "waking"):
      return grow(s,p,sleep,contrast)
     for k,v in best:m.params[k]=np.array([v]);opt.m[k]=np.zeros(1);opt.v[k]=np.zeros(1)
     if len(best)==2:m.width+=1
     return [k for k,v in best]
    return grow(sequence,prompt_len,sleep,contrast)
