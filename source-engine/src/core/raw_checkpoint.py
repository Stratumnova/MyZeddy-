import os, json
import numpy as np

class GenericAdam:
    def __init__(self,params,total_steps=600,lr=.0015,max_norm=1.):
        self.params=params;self.total_steps=total_steps;self.lr=lr;self.max_norm=max_norm;self.step=0
        self.m={k:np.zeros_like(v) for k,v in params.items()}
        self.v={k:np.zeros_like(v) for k,v in params.items()}
    def sync_shapes(self):
        for k,p in self.params.items():
            for bank in (self.m,self.v):
                old=bank[k]
                if old.shape!=p.shape:
                    new=np.zeros_like(p);new[tuple(slice(0,s) for s in old.shape)]=old;bank[k]=new
    def update(self,grad_sums,count):
        if count<1 or grad_sums.keys()!=self.params.keys(): raise ValueError("invalid batch")
        self.sync_shapes()
        g={k:v/count for k,v in grad_sums.items()}
        norm=float(np.sqrt(sum(np.sum(v*v) for v in g.values())))
        if not np.isfinite(norm): raise FloatingPointError("nonfinite gradient")
        rate=self.lr*.5*(1+np.cos(np.pi*(self.step%self.total_steps)/self.total_steps))
        self.step+=1
        for k,p in self.params.items():
            d=g[k]*min(1.,self.max_norm/max(norm,1e-30))
            self.m[k]=.9*self.m[k]+.1*d;self.v[k]=.999*self.v[k]+.001*d*d
            p-=rate*(self.m[k]/(1-.9**self.step))/(np.sqrt(self.v[k]/(1-.999**self.step))+1e-8)
        return rate,norm,norm>self.max_norm

def save_checkpoint(path,m,opt,rng,meta):
    tmp=path.with_suffix(".tmp.npz")
    with tmp.open("wb") as f:
        np.savez(f,**m.params,**{"m_"+k:v for k,v in opt.m.items()},**{"v_"+k:v for k,v in opt.v.items()},meta=json.dumps(dict(meta,width=m.width,attention_width=m.attention_width,step=opt.step,rng=rng.bit_generator.state,train_sat=m.peak_train_sat,exam_sat=m.peak_exam_sat,total_steps=opt.total_steps)))
        f.flush();os.fsync(f.fileno())
    tmp.replace(path)
