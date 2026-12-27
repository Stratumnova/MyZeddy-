"""Isolated post-Adam tagged trial; invoked only through guarded rehabilitation."""
import numpy as np
def trial_update(opt, gradients, count, scales, owner_high=False, max_delta=.015):
    if set(scales)!=set(opt.params): raise ValueError("scale coverage")
    if not np.isfinite(max_delta) or not 0<max_delta<=.015: raise ValueError("delta cap")
    if any(not np.isfinite(s) or not .05<=s<=15 or s>5 for s in scales.values()): raise ValueError("scale authorization")
    before={k:v.copy() for k,v in opt.params.items()}
    m={k:v.copy() for k,v in opt.m.items()};v={k:a.copy() for k,a in opt.v.items()};step=opt.step
    try:
        info=opt.update(gradients,count)
        report={}
        for k,a in opt.params.items():
            delta=a-before[k];scaled=delta*scales[k]
            if not np.all(np.isfinite(scaled)) or np.any(np.abs(scaled)>max_delta): raise ValueError("displacement cap")
            a[...] = before[k]+scaled
            report[k]=(float(np.linalg.norm(delta)),float(np.linalg.norm(a-before[k])))
        return info,report
    except Exception:
        for k,a in opt.params.items():a[...] = before[k]
        opt.m=m;opt.v=v;opt.step=step
        raise
