"""Analysis-only local scan. No lesson text, sealed exams, raw checkpoints, secrets or executable files."""
from pathlib import Path
import json,math,re,zipfile,tempfile,os,hashlib,datetime
MAX_BYTES=24*1024*1024
def create(base,root,include_answers=False):
    import exchange as ex, numpy as np, release_journal as rj
    from collections import Counter
    import mobile_xray as xr
    if type(include_answers) is not bool:raise ValueError("Invalid scan option.")
    root=Path(root);base=Path(base);ed=root/'z111/engine'
    cfg=ex.load(ed/'r12-run.json');run=Path(cfg['run_dir'])
    if run!=root/'runs'/cfg['run_id']:raise ValueError('Run identity invalid.')
    with rj.Lock(ed,shared=True):
        cfg=ex.load(ed/'r12-run.json')
        if Path(cfg['run_dir'])!=run:raise ValueError('Run changed; review again.')
        timeline=ex.checkpoint_reports(root,cfg);snapshots=[];total=0
        import mobile_control as mc
        state=mc.completion_status(root,cfg,mc.status(root))
        if state['at_set_boundary'] and not state['run_complete']:
            raise ValueError('Final checkpoint exists but Sleep/exam publication is not yet verified and idle. Wait or recover the exam, then export again.')
        for record in reversed(timeline[-25:]):
            j=ex.load(run/f"joint-{record['step']:05d}.json")
            p=run/j['checkpoint']
            if ex.sha(p)!=record['neural_sha256']:raise ValueError('Checkpoint changed.')
            with np.load(p,allow_pickle=False) as z:
                meta=json.loads(str(z['meta'].item()))
                if meta.get('step')!=record['step'] or meta.get('data_hash') not in [cfg['curriculum_sha256'],*[x['sha256'] for x in cfg.get('lineage',[])]]:raise ValueError('Checkpoint identity changed.')
                keys=sorted(k for k in z.files if re.fullmatch(r'[dior]:\d+:\d+',k))
                if len(keys)>30000:raise ValueError('Checkpoint exceeds scan limit.')
                if total+len(keys)>120000:break
                rows=[]
                for k in keys:
                    f,i,t=k.split(':');w=float(z[k][0])
                    if not math.isfinite(w):raise ValueError('Nonfinite weight.')
                    rows.append(dict(key=k,family=f,source=int(i),target=int(t),weight=w))
                if ex.sha(p)!=record['neural_sha256']:raise ValueError('Checkpoint changed during scan.')
                total+=len(rows)
                metrics={k:v for k,v in record.items() if type(v) in (int,float,bool) and k not in ('step','weights','width')}
                qc=Counter();ac=Counter();qb=Counter();ab=Counter()
                items=meta.get('presented',[])
                for _,q,b,_ in items:
                    q=bytes.fromhex(q);b=bytes.fromhex(b)
                    qb.update(q);ab.update(b);qc.update(q.decode('utf-8','replace'));ac.update(b.decode('utf-8','replace'))
                ins={x['source'] for x in rows if x['family'] in 'di'}
                outs={x['target'] for x in rows if x['family'] in 'do'}
                xray=dict(families=dict(Counter(x['family'] for x in rows)),positive=sum(x['weight']>0 for x in rows),negative=sum(x['weight']<0 for x in rows),
                    bytes=[dict(byte=i,question_count=qb[i],answer_count=ab[i],input_connected=i in ins,output_connected=i in outs) for i in range(256)],
                    characters=[xr.character_row(c,qc[c],ac[c],ins,outs) for c in sorted(qc.keys()|ac.keys())],
                    presented=len(items),eos_connected=256 in outs)
                if record['step'] and record['step']%100==0:
                    from mobile_exam import read
                    exam=read(root,record['step'])
                    xray['exam']=exam if exam.get('available') else dict(available=False,state=exam.get('state','unavailable'))
                # Forward-only answer observations on the most recent committed save; bounded and explicitly scoped.
                if record is timeline[-1] and items:
                    start=max(0,len(items)-100);ans=[]
                    for offset in range(start,len(items),25):
                        for v in xr.inspect(root,'xray-answers',dict(step=record['step'],offset=offset))['answers']:
                            if not include_answers:
                                v={k:z for k,z in v.items() if k not in ('question','target','answer','answer_hex')}
                            ans.append(v)
                    xray['answers']=ans;xray['answer_scope']=dict(first_offset=start,count=len(ans),total=len(items),includes_text=include_answers)
                snapshots.append(dict(step=record['step'],width=meta['width'],weights=len(rows),pathways=rows,metrics=metrics,checkpoint_sha256=record['neural_sha256'],xray=xray))
        if not snapshots:
            snapshots=[dict(step=0,width=1,weights=0,pathways=[],unborn=True)]
        snapshots.reverse()
        data=dict(schema='myzeddy-observatory-v1',engine='android-zeddy',model='Zeddy',seed=ex.load(ed/'z111-settings.json')['seed'],scope='recent verified committed checkpoints only' if timeline else 'unborn zero-state illustration; no committed checkpoint',snapshots=snapshots,total_committed=len(timeline))
        # Preserve sanitized trial telemetry separately from committed checkpoint evidence.
        events=[]
        for offset in range(0,500,100):
            page=xr.inspect(root,'xray-sleep',dict(offset=offset));events.extend(page['events'])
            if page['next_offset'] is None:break
        data['sleep']=dict(events=events,more=page['next_offset'] is not None,scope='trial events, not committed weights')
        # Recheck the final boundary just before publication, so a newly completed
        # checkpoint is never represented as complete with unverified exam evidence.
        final_state=mc.completion_status(root,cfg,mc.status(root))
        if final_state['at_set_boundary'] and (not final_state['run_complete'] or not timeline or timeline[-1]['step']!=cfg['lessons']):
            raise ValueError('Set boundary changed during export. Refresh and export after verified completion.')
        data['details_version']=3
        data['captured_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        data['run_completion']=final_state
        raw=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
        if len(raw)>MAX_BYTES-1024:raise ValueError('Scan exceeds viewer limit.')
        dest=base/'observatory-export.zip'
        fd,tmp=tempfile.mkstemp(prefix='observatory-',suffix='.tmp',dir=base);os.close(fd)
        try:
            with zipfile.ZipFile(tmp,'w',zipfile.ZIP_STORED) as z:z.writestr('scan.json',raw)
            with open(tmp,'rb') as f:os.fsync(f.fileno())
            os.replace(tmp,dest)
        finally:Path(tmp).unlink(missing_ok=True)
        return dict(filename='Zeddy-Observatory-scan.zip',sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),snapshots=len(snapshots),bytes=dest.stat().st_size)
