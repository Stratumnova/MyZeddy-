import math,json
from pathlib import Path
import numpy as np
from .raw_checkpoint import GenericAdam,save_checkpoint
from .ab_resource import ABResourceGuard
BASE=Path(__file__).resolve().parents[2]
ROOT=BASE/"benchmarks/zeddy-pure"
BENCH=BASE/"benchmarks/core-ab"
MAILBOX=BASE/"local_sd_mirror/Zeddy/mailbox"

def encode_bytes(text):return list(text.encode("utf-8"))

class ZeddyPureBranch:
    """Scalar graph. Only allocated edges participate in propagation."""
    def __init__(self,width=0,seed=52):
        self.width=width;self.attention_width=0;self.params={}
        self.peak_train_sat=self.peak_exam_sat=0.;self.sat_counts=(0,0)
    def param_count(self):return len(self.params)
    def empty_weight_stats(self,thresh=.01):
        n=len(self.params);e=sum(abs(v[0])<thresh for v in self.params.values())
        return dict(total=n,empty=int(e),active=int(n-e),empty_pct=100*e/max(1,n))
    def edges(self):
        return [(key,key.split(":")[0],tuple(map(int,key.split(":")[1:])),float(v[0])) for key,v in self.params.items()]
    def tick(self,byte,prev,edges):
        h={};z={}
        for _,kind,idx,w in edges:
            if kind=="i" and idx[0]==byte:h[idx[1]]=h.get(idx[1],0.)+w
            elif kind=="r" and idx[0] in prev:h[idx[1]]=h.get(idx[1],0.)+prev[idx[0]]*w
        h={k:math.tanh(v) for k,v in h.items()}
        for _,kind,idx,w in edges:
            if kind=="d" and idx[0]==byte:z[idx[1]]=z.get(idx[1],0.)+w
            elif kind=="o" and idx[0] in h:z[idx[1]]=z.get(idx[1],0.)+h[idx[0]]*w
        return h,z
    def forward(self,token_ids,mode="train"):
        edges=self.edges();prev={};rows=[];cache=[];sat=0
        for byte in token_ids:
            h,z=self.tick(byte,prev,edges);rows.append(z);cache.append((byte,prev,h));prev=h
            n=sum(abs(v)>=.95 for v in h.values());sat+=n
            attr="peak_train_sat" if mode=="train" else "peak_exam_sat"
            setattr(self,attr,max(getattr(self,attr),n/max(1,self.width)))
        if mode=="train":self.sat_counts=(sat,len(token_ids)*self.width)
        return rows,cache
    @staticmethod
    def prob(z):
        shift=max(0.,max(z.values(),default=0.))
        base=math.exp(-shift);e={k:math.exp(v-shift) for k,v in z.items()}
        den=(256-len(e))*base+sum(e.values())
        return base/den,{k:v/den for k,v in e.items()},shift+math.log(den)
    def loss_and_grad(self,token_ids,prompt_len,details=False):
        rows,cache=self.forward(token_ids);edges=self.edges()
        g={k:0. for k in self.params};start=prompt_len-1;count=len(token_ids)-1-start
        if count<=0:raise ValueError("no targets")
        loss=0.;future={};candidates={};residual=[]
        for t in reversed(range(len(token_ids))):
            byte,prev,h=cache[t];z=rows[t];dh=dict(future);future={}
            if start<=t<len(token_ids)-1:
                target=token_ids[t+1];base,pr,logden=self.prob(z);loss+=logden-z.get(target,0.)
                def dl(k):return (pr.get(k,base)-(k==target))/count
                if details:
                    key=f"d:{byte}:{target}";candidates[key]=candidates.get(key,0.)+dl(target)
                    residual.append((abs(dl(target)),byte,target))
                    for j,v in h.items():
                        key=f"o:{j}:{target}";candidates[key]=candidates.get(key,0.)+v*dl(target)
                for key,kind,idx,w in edges:
                    if kind=="d" and idx[0]==byte:g[key]+=dl(idx[1])
                    elif kind=="o" and idx[0] in h:
                        g[key]+=h[idx[0]]*dl(idx[1]);dh[idx[0]]=dh.get(idx[0],0.)+w*dl(idx[1])
            d={j:v*(1-h.get(j,0.)**2) for j,v in dh.items()}
            if details:
                for j,v in d.items():
                    key=f"i:{byte}:{j}";candidates[key]=candidates.get(key,0.)+v
                    for k,x in prev.items():
                        key=f"r:{k}:{j}";candidates[key]=candidates.get(key,0.)+x*v
            for key,kind,idx,w in edges:
                if kind=="i" and idx[0]==byte:g[key]+=d.get(idx[1],0.)
                elif kind=="r" and idx[0] in prev:
                    g[key]+=prev[idx[0]]*d.get(idx[1],0.)
                    future[idx[0]]=future.get(idx[0],0.)+w*d.get(idx[1],0.)
        result=(loss/count,{k:np.array([v]) for k,v in g.items()})
        return (*result,candidates,residual) if details else result
    def grow(self,seq,plen,opt,rng,limit=1,ceiling=500,force_width=False):
        if not limit or self.param_count()>=ceiling:return 0
        loss,_,cand,res=self.loss_and_grad(seq,plen,True)
        budget=min(limit,ceiling-self.param_count())
        proposals=[[(k,-opt.lr*v)] for k,v in cand.items() if k not in self.params and abs(v)>1e-12]
        proposals.sort(key=lambda a:abs(a[0][1]),reverse=True)
        # A new hidden path needs two edges to escape the zero-gradient deadlock.
        if budget>=2 and res:
            e,byte,target=max(res);j=self.width
            v=math.sqrt(opt.lr*e)
            proposals.append([(f"i:{byte}:{j}",v),(f"o:{j}:{target}",v)])
        best=None;gain=0.
        for proposal in proposals[:8]+(proposals[-1:] if proposals and len(proposals[-1])==2 else []):
            if len(proposal)>budget:continue
            old=self.width
            for k,v in proposal:self.params[k]=np.array([v])
            if len(proposal)==2:self.width+=1
            trial=self.loss_and_grad(seq,plen)[0]
            for k,v in proposal:del self.params[k]
            self.width=old
            if loss-trial>gain+1e-14:best=proposal;gain=loss-trial
        if best is None:return 0
        for k,v in best:
            self.params[k]=np.array([v]);opt.m[k]=np.zeros(1);opt.v[k]=np.zeros(1)
        if len(best)==2:self.width+=1
        return len(best)

def restore(path,digest,steps,branch=None):
    with np.load(path,allow_pickle=False) as z:
        meta=json.loads(str(z["meta"]))
        if branch is not None and meta.get("branch")!=branch:raise ValueError("checkpoint branch mismatch")
        if meta["data_hash"]!=digest:
            if branch is None or not meta.get("packet_complete") or meta["step"]!=meta.get("packet_end"):raise ValueError("checkpoint mismatch")
            prev=meta["data_hash"]
            print(f"curriculum update: {prev} -> {digest}",flush=True)
            meta.setdefault("curriculum_history",[]).append(dict(step=meta["step"],prev_data_hash=prev,new_data_hash=digest))
            meta["data_hash"]=digest
        m=ZeddyPureBranch(meta["width"]);m.attention_width=meta["attention_width"]
        opt=GenericAdam(m.params,meta.get("total_steps",1000));opt.step=meta["step"]
        for k in z.files:
            if k=="meta" or k.startswith(("m_","v_")):continue
            m.params[k]=z[k].copy();opt.m[k]=z["m_"+k].copy();opt.v[k]=z["v_"+k].copy()
        rng=np.random.default_rng();rng.bit_generator.state=meta["rng"]
        m.peak_train_sat=meta["train_sat"];m.peak_exam_sat=meta["exam_sat"]
    return m,opt,rng,meta
