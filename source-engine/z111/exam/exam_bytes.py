"""Autonomous byte X-ray of a verified committed training checkpoint; optional exhaustive shared-weight ablation.
Usage: python3 -I exam_bytes.py STEP [--start LESSON] [--end LESSON] [--ablate]
No sealed exam material, neural writes, or training. Reports go in the existing run's exam-report directory.
"""
import argparse,hashlib,json,sys
from pathlib import Path
REPO=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(REPO/'z111/engine'),str(REPO)]
from byte_tracking import score,summarize
from completion_candidate import observe
from shared_pathways import map_shared
def main():
    import trainer_candidate as tc
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',type=int);p.add_argument('--start',type=int,default=1);p.add_argument('--end',type=int);p.add_argument('--ablate',action='store_true');p.add_argument('--run-dir',type=Path);args=p.parse_args()
    root=args.run_dir or Path(tc.RUN['run_dir']);
    if root.name!=tc.RUN['run_id']:raise ValueError('run identity')
    step=args.step; end=args.end if args.end is not None else step
    if not 1<=args.start<=end<=step:raise ValueError('lesson range')
    sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
    parent=None
    for k in range(0,step+1,25):
        j=root/f'joint-{k:05d}.json'; marker=json.loads(j.read_bytes())
        if marker.get('run_id')!=tc.RUN['run_id'] or marker['step']!=k or marker['parent']!=parent:raise ValueError('checkpoint chain')
        for name,digest in ((marker['checkpoint'],marker['neural_sha']),(marker['governance'],marker['governance_sha'])):
            if Path(name).name!=name or sha(root/name)!=digest:raise ValueError('checkpoint integrity')
        parent=sha(j)
    if marker['step']!=step:raise ValueError('not a committed checkpoint')
    model,_,meta=tc.Trainer.load_neural(root/marker['checkpoint'])
    if meta['step']!=step:raise ValueError('checkpoint step')
    items={k:(bytes.fromhex(q),bytes.fromhex(a),g) for k,q,a,g in meta['presented'] if args.start<=k<=end}
    if set(items)!=set(range(args.start,end+1)):raise ValueError('presented lesson coverage')
    obs={k:observe(model,q) for k,(q,a,g) in items.items()}
    report=dict(schema='zeddy-byte-xray-v2',step=step,checkpoint_sha=marker['neural_sha'],start=args.start,end=end,weights=len(model.params),summary=summarize(items,obs),
                items={str(k):score(obs[k],a) for k,(q,a,g) in items.items()})
    if args.ablate:report['shared_pathways']=map_shared(model,items,obs)
    out=root.with_name(root.name+'-exam');out.mkdir(exist_ok=True)
    path=out/f'byte-xray-{step:05d}-{args.start}-{end}{"-shared" if args.ablate else ""}.json'
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(report,indent=2));tmp.replace(path)
    print(json.dumps(dict(file=str(path),summary=report['summary'],shared={k:v for k,v in report.get('shared_pathways',{}).items() if k!='weights'})))
if __name__=='__main__':main()
