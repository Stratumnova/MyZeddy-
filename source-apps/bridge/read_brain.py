"""Read only committed model. No model save, no training, no exam disclosure."""
import json,math
from collections import Counter
from pathlib import Path
import curriculum_policy as cp
import exchange as ex
def inspect(root,action,args):
    import release_journal as rj,make_release_audit as mra
    root=Path(root);engine=root/'z111/engine'
    with rj.Lock(engine,shared=True):
        if rj.pending(engine) or (root/mra.MANIFEST).read_bytes()!=mra.manifest_bytes(engine,root):raise ValueError('Engine integrity not established.')
        cfg=ex.load(engine/'r12-run.json')
        if not cfg.get('curriculum_file'):raise ValueError('Zeddy is not born yet.')
        timeline=ex.checkpoint_reports(root,cfg)
        if not timeline:raise ValueError('No committed brain yet.')
        import trainer_candidate as tc
        from completion_candidate import observe
        from joint_commit import recover
        tc.verify_release_integrity()
        run=Path(cfg['run_dir']);model,opt,meta,_,_,_,parent=recover(run,tc.Trainer.load_neural)
        if meta['step']!=timeline[-1]['step'] or parent!=timeline[-1]['joint_sha256']:raise ValueError('Checkpoint changed during read; refresh.')
        if meta.get('data_hash')=='fixture':raise ValueError('Fixture is not a live model.')
        if action=='talk':
            q=args.get('question')
            if type(q) is not str or not q or len(q.encode())>4096:raise ValueError('Enter 1–4096 UTF-8 bytes.')
            sealed,_,_=cp.load_catalog(root)
            if q in sealed:raise ValueError('This question is reserved; choose another.')
            ob=observe(model,q.encode(),64)
            return dict(step=meta['step'],answer=ob.raw.decode('utf-8','replace'),hex=ob.raw.hex(),eos=ob.terminated,truncated=ob.budget_exhausted)
        if action=='brain':
            offset=args.get('offset',0)
            if type(offset) is not int or offset<0:raise ValueError('Invalid page.')
            weights=sorted(model.params.items())
            return dict(step=meta['step'],weights=len(weights),families=dict(Counter(k.split(':')[0] for k,v in weights)),sleeps=meta.get('sleep_cycles',0),width=model.width,pathways=[dict(key=k,weight=float(v[0])) for k,v in weights[offset:offset+100]],next_offset=offset+100 if offset+100<len(weights) else None)
        raise ValueError('Unknown read operation.')
