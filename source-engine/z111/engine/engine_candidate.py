"""Isolated engine extension; inherited sparse forward/backprop/growth."""
from src.core.raw_sparse_engine import ZeddyPureBranch
from completion_candidate import COMPLETE
import math,json
from pathlib import Path
import numpy as np
SETTINGS=json.loads(Path(__file__).with_name("z111-settings.json").read_text())
SPACE=32
def target_weight(b):
    """Single-byte weight. Full sequences use character_credit.weights."""
    return float(SETTINGS["stop_share"]) if b==COMPLETE else float(SETTINGS["space_share"]) if b==SPACE else 1.
class CompletionBranch(ZeddyPureBranch):
    @staticmethod
    def prob(z):
        shift=max(0.,max(z.values(),default=0.))
        base=math.exp(-shift);e={k:math.exp(v-shift) for k,v in z.items()}
        den=(257-len(e))*base+sum(e.values())
        return base/den,{k:v/den for k,v in e.items()},shift+math.log(den)
    def tick(self,byte,prev,edges):
        if byte==COMPLETE:raise ValueError("completion is not an input byte")
        return super().tick(byte,prev,edges)
    def forward(self,token_ids,mode="train"):
        # Final completion target has no input transition.
        if token_ids and token_ids[-1]==COMPLETE:
            rows,cache=super().forward(token_ids[:-1],mode)
            return rows+[{}],cache+[(0,{}, {})]
        return super().forward(token_ids,mode)
    def loss_and_grad(self,token_ids,prompt_len,details=False):
        if SETTINGS["eos_gate"]:raise ValueError("zeddy111 runs with the EOS gate off")
        for w in (SETTINGS["stop_share"],SETTINGS["space_share"]):
            if not 0.<w<=1.:raise ValueError("stop/space share")
        if not token_ids or token_ids[-1]!=COMPLETE:return super().loss_and_grad(token_ids,prompt_len,details)
        return self._weighted(token_ids,prompt_len,details)
    def _weighted(self,token_ids,prompt_len,details):
        rows,cache=self.forward(token_ids);edges=self.edges()
        g={k:0. for k in self.params};start=prompt_len-1;last=len(token_ids)-2
        if len(token_ids)-1-start<=0:raise ValueError("no targets")
        from character_credit import weights
        credit=weights(token_ids,prompt_len,target_weight(COMPLETE),target_weight(SPACE))
        wt=lambda t:credit[t-start]
        count=sum(wt(t) for t in range(start,len(token_ids)-1))
        loss=0.;future={};candidates={};residual=[]
        for t in reversed(range(len(token_ids))):
            byte,prev,h=cache[t];z=rows[t];dh=dict(future);future={}
            if start<=t<len(token_ids)-1 and wt(t)>0.:
                w=wt(t);target=token_ids[t+1];base,pr,logden=self.prob(z);loss+=w*(logden-z.get(target,0.))
                def dl(k):return w*(pr.get(k,base)-(k==target))/count
                if details:
                    key=f"d:{byte}:{target}";candidates[key]=candidates.get(key,0.)+dl(target)
                    residual.append((abs(dl(target)),byte,target))
                    for j,v in h.items():
                        key=f"o:{j}:{target}";candidates[key]=candidates.get(key,0.)+v*dl(target)
                for key,kind,idx,ww in edges:
                    if kind=="d" and idx[0]==byte:g[key]+=dl(idx[1])
                    elif kind=="o" and idx[0] in h:
                        g[key]+=h[idx[0]]*dl(idx[1]);dh[idx[0]]=dh.get(idx[0],0.)+ww*dl(idx[1])
            d={j:v*(1-h.get(j,0.)**2) for j,v in dh.items()}
            if details:
                for j,v in d.items():
                    key=f"i:{byte}:{j}";candidates[key]=candidates.get(key,0.)+v
                    for k,x in prev.items():
                        key=f"r:{k}:{j}";candidates[key]=candidates.get(key,0.)+x*v
            for key,kind,idx,ww in edges:
                if kind=="i" and idx[0]==byte:g[key]+=d.get(idx[1],0.)
                elif kind=="r" and idx[0] in prev:
                    g[key]+=prev[idx[0]]*d.get(idx[1],0.)
                    future[idx[0]]=future.get(idx[0],0.)+ww*d.get(idx[1],0.)
        result=(loss/count,{k:np.array([v]) for k,v in g.items()})
        return (*result,candidates,residual) if details else result
