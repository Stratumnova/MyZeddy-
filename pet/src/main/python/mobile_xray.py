"""Bounded, read-only X-rays over verified committed data, never sealed exam text."""
from pathlib import Path
from collections import Counter
import json, re, math
def page(a,limit=100):
    o=a.get('offset',0)
    if type(o) is not int or o<0:raise ValueError('Invalid page offset.')
    return o,limit
def clean(x):
    if type(x) in (int,bool) or x is None:return x
    if type(x) is float:return x if math.isfinite(x) else None
    if type(x) is str and (re.fullmatch(r'[dior]:\d+:\d+',x) or x in ('accepted','rolled_back','rejected','kept','refused')):return x
    if isinstance(x,list):return [clean(v) for v in x[:500]]
    if isinstance(x,dict):return {k:clean(v) for k,v in x.items() if isinstance(k,str) and re.fullmatch(r'[A-Za-z0-9_:-]{1,70}',k)}
    return None
def character_row(c,question_count,answer_count,inputs,outputs):
    raw=list(c.encode('utf-8'))
    ins=[b for b in raw if b in inputs];outs=[b for b in raw if b in outputs]
    return dict(character=c,unicode=f'U+{ord(c):04X}',utf8=c.encode().hex(),utf8_bytes=raw,
        question_count=question_count,answer_count=answer_count,input_bytes=ins,output_bytes=outs,
        connected_input_bytes=ins,connected_output_bytes=outs,
        missing_input_bytes=[b for b in raw if b not in inputs],missing_output_bytes=[b for b in raw if b not in outputs])

def inspect(root,action,a):
    import exchange as ex,run_control as rc
    import numpy as np
    root=Path(root);cfg=ex.load(root/'z111/engine/r12-run.json');run=Path(cfg['run_dir'])
    if run!=root/'runs'/cfg['run_id']:raise ValueError('Run path invalid.')
    timeline=ex.checkpoint_reports(root,cfg)
    if action=='xray-history':return dict(checkpoints=timeline,scope='verified commits',unborn=not timeline)
    if action=='xray-weight-history':
        key=a.get('key')
        if type(key) is not str or not re.fullmatch(r'[dior]:[0-9]+:[0-9]+',key):raise ValueError('Specify a pathway key, e.g. d:65:65.')
        o,n=page(a);rows=[]
        for v in timeline[o:o+n]:
            j=ex.load(run/f"joint-{v['step']:05d}.json")
            with np.load(run/j['checkpoint'],allow_pickle=False) as z:
                val=float(z[key][0]) if key in z.files else None
                rows.append(dict(step=v['step'],weight=val,present=val is not None))
        return dict(key=key,history=rows,next_offset=o+n if o+n<len(timeline) else None,scope='verified committed checkpoints only')
    if action=='xray-sleep':
        o,n=page(a);p=run/'sleep-xray.jsonl';events=[];total=0
        if p.is_file() and not p.is_symlink():
            with p.open() as f:
                for line in f:
                    try:v=json.loads(line)
                    except ValueError:continue
                    if a.get('step') is not None and v.get('step')!=a['step']:continue
                    if o<=total<o+n:
                        c=clean(v);c['event']=v.get('event') if re.fullmatch(r'[a-z_]{1,60}',str(v.get('event'))) else 'unknown'
                        events.append(c)
                    total+=1
        return dict(events=events,next_offset=o+n if o+n<total else None,scope='trial events, not committed weights')
    if not timeline:return dict(unborn=True,step=None,weights=0,reason='No committed brain yet.')
    step=a.get('step',timeline[-1]['step'])
    if type(step) is not int or step not in {x['step'] for x in timeline}:raise ValueError('Choose an existing committed save.')
    j=ex.load(run/f'joint-{step:05d}.json')
    with np.load(run/j['checkpoint'],allow_pickle=False) as z:
        meta=json.loads(str(z['meta'].item()));params={k:z[k].copy() for k in z.files if re.fullmatch(r'[dior]:\d+:\d+',k)}
    if meta.get('data_hash') not in [cfg['curriculum_sha256'],*[x['sha256'] for x in cfg.get('lineage',[])]]:raise ValueError('Checkpoint curriculum mismatch.')
    if action=='xray-connections':return connectivity(params,meta,step,a)
    if action in ('xray-pathways','xray-brain'):
        o,n=page(a);rows=[]
        for k,v in sorted(params.items()):
            f,i,j=k.split(':');w=float(v[0])
            if a.get('family') and f!=a['family']:continue
            if a.get('node') is not None and (a['node'] not in (int(i),int(j))):continue
            rows.append(dict(key=k,family=f,source=int(i),target=int(j),weight=w))
        return dict(step=step,weights=len(params),width=meta['width'],families=dict(Counter(k[0] for k in params)),
            positive=sum(float(v[0])>0 for v in params.values()),negative=sum(float(v[0])<0 for v in params.values()),
            eos_edges=sum(k.split(':')[-1]=='256' and k[0] in 'do' for k in params),
            pathways=rows[o:o+n],next_offset=o+n if o+n<len(rows) else None)
    if action=='xray-characters':
        counts=Counter();ans=Counter()
        for _,q,b,_ in meta.get('presented',[]):
            counts.update(bytes.fromhex(q).decode('utf-8','replace'));ans.update(bytes.fromhex(b).decode('utf-8','replace'))
        inputs={int(k.split(':')[1]) for k in params if k[0] in 'di'}
        outputs={int(k.split(':')[2]) for k in params if k[0] in 'do'}
        o,n=page(a);rows=[character_row(c,counts[c],ans[c],inputs,outputs) for c in sorted(counts.keys()|ans.keys())]
        return dict(step=step,inputs=sorted(inputs),outputs=sorted(outputs),characters=rows[o:o+n],next_offset=o+n if o+n<len(rows) else None,
            meaning='Exposure and byte connectivity, not proof of character mastery')
    if action=='xray-answers' or action=='talk':
        from engine_candidate import CompletionBranch
        from completion_candidate import observe,cutoff_reason
        from byte_tracking import score
        import curriculum_policy as cp
        sealed,_,_=cp.load_catalog(root);m=CompletionBranch(meta['width']);m.params=params
        if action=='talk':
            q=a.get('question')
            if type(q) is not str or not q or len(q.encode())>4096 or q in sealed:raise ValueError('Question invalid or sealed.')
            v=observe(m,q.encode())
            return dict(step=step,answer=v.raw.decode('utf-8','replace'),hex=v.raw.hex(),eos=v.terminated,reason=cutoff_reason(v),truncated=v.budget_exhausted)
        o,n=page(a,25);items=meta.get('presented',[]);rows=[]
        for k,q,b,_ in items[o:o+n]:
            q=bytes.fromhex(q);b=bytes.fromhex(b)
            if q.decode('utf-8','replace') in sealed:raise ValueError('Training history overlaps protected exam.')
            v=observe(m,q);h={};logits={};edges=m.edges()
            for byte in q:h,logits=m.tick(byte,h,edges)
            right=[]
            for target in b:
                right.append(max(range(257),key=lambda i:logits.get(i,0.))==target);h,logits=m.tick(target,h,edges)
            margin=logits.get(256,0.)-max(logits.get(i,0.) for i in range(256))
            bs=score(v,b)
            rows.append(dict(byte_positions=bs["positions"],ordered_prefix_bytes=bs["prefix"],exact_bytes=bs["exact_bytes"],premature_stop=bs["premature_stop"],empty_stop=bs["empty_stop"],overrun=bs["overrun"],lesson=k,question=q.decode('utf-8','replace'),target=b.decode('utf-8','replace'),answer=v.raw.decode('utf-8','replace'),
                answer_hex=v.raw.hex(),eos=v.terminated,reason=cutoff_reason(v),truncated=v.budget_exhausted,exact=v.raw==b and v.terminated,forced_bytes=right,forced_eos_margin=margin))
        return dict(step=step,answers=rows,next_offset=o+n if o+n<len(items) else None)
    if action=='xray-exam':
        if step<=0 or step%100:return dict(step=step,available=False,reason='Not a Sleep boundary.')
        from mobile_exam import read
        return read(root,step)
    raise ValueError('Unknown X-ray.')

def connectivity(params,meta,step,a):
    from collections import defaultdict
    inputs=defaultdict(set);outputs=defaultdict(set)
    direct_in=Counter();direct_out=Counter();hidden=defaultdict(set)
    for key in params:
        family,x,y=key.split(':');x=int(x);y=int(y)
        if family=='d':direct_in[x]+=1;direct_out[y]+=1
        elif family=='i':inputs[x].add(y)
        elif family=='o':outputs[y].add(x)
        elif family=='r':hidden[x].add(y)
    chars=set()
    for _,q,b,_ in meta.get('presented',[]):
        for value in (q,b):chars.update(bytes.fromhex(value).decode('utf8','replace'))
    def ids(nodes):
        return ', '.join('H'+str(x) for x in sorted(nodes)) or '—'
    def line(b):
        return f'{b} · 0x{b:02X}   IN {direct_in[b]+len(inputs[b])}   OUT {direct_out[b]+len(outputs[b])}\n  To {ids(inputs[b])}   From {ids(outputs[b])}'
    rows=[]
    for c in sorted(chars):
        name={' ':'SPACE','\n':'NEWLINE','\t':'TAB'}.get(c,c if c.isprintable() else repr(c))
        rows.append(f'{name}   U+{ord(c):04X}\n'+'\n'.join(line(b) for b in c.encode()))
    seen={b for c in chars for b in c.encode()}
    for b in sorted((set(inputs)|set(outputs)|set(direct_in)|set(direct_out))-seen):
        rows.append(('STOP' if b==256 else 'Raw byte')+'\n'+line(b))
    rows.extend(f'H{x} → {ids(ys)}' for x,ys in sorted(hidden.items()))
    o,n=page(a,16)
    return dict(step=step,entries=rows[o:o+n],next_offset=o+n if o+n<len(rows) else None)
