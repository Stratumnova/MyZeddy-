"""Owner-authored sealed exams. No training, optimizer, inference or assistant access."""
from pathlib import Path
import json,hashlib,random,secrets,re,collections
LIMIT=250

def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def validate(doc):
    if not isinstance(doc,dict) or not isinstance(doc.get('title'),str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _.-]{0,59}',doc['title']):raise ValueError('Exam name: 1–60 letters, digits, spaces, dots, underscores or dashes.')
    items=doc.get('items')
    if not isinstance(items,list) or not 1<=len(items)<=LIMIT:raise ValueError('Use 1–250 exam questions.')
    seen=set()
    for i,x in enumerate(items,1):
        if not isinstance(x,dict) or set(x)!= {'prompt','answer','subject'} or any(type(x[k]) is not str or not x[k] or len(x[k].encode())>2048 for k in x):raise ValueError(f'Item {i}: nonempty subject, prompt and expected answer (max 2048 bytes each).')
        if x['prompt'] in seen:raise ValueError(f'Item {i}: duplicate prompt.')
        seen.add(x['prompt'])
    return doc

def blocked(root,v):
    import curriculum_policy as cp,exchange as ex,queue_plan as qp,companion as c
    qs,_,_=cp.load_catalog(root)
    accepted,_=cp.load_accepted(root,qs)
    return qs|{r[1] for r in ex.history(root)+qp.rows(v)+v.get('rows',[])}|{x[1] for x in accepted}

def check(doc,root,v):
    validate(doc)
    blocked_set=blocked(root,v)
    conflicts=sum(x['prompt'] in blocked_set for x in doc['items'])
    if conflicts:raise ValueError(f'{conflicts} prompt(s) overlap a lesson, queued/draft material, accepted answer or sealed exam. Use independent prompts.')
    return doc

def generate(a,root,v):
    count=a.get('count');seed=a.get('seed');rule=a.get('rule')
    if type(count) is not int or not 1<=count<=LIMIT:raise ValueError('Choose 1–250 questions.')
    if seed is None:seed=secrets.randbelow(2**31)
    if type(seed) is not int or not 0<=seed<2**63:raise ValueError('Seed must be a nonnegative integer below 2^63.')
    rng=random.Random(seed);reserved=blocked(root,v);items=[];seen=set()
    def add(q,ans,sub):
        if q not in reserved and q not in seen:
            seen.add(q);items.append(dict(prompt=q,answer=ans,subject=sub))
    if rule=='copy':
        candidates=a.get('candidates')
        if not isinstance(candidates,list) or len(candidates)>2000 or any(type(q) is not str or not q or len(q.encode())>2048 for q in candidates):raise ValueError('Supply up to 2000 nonempty candidate strings, one per line.')
        candidates=list(dict.fromkeys(candidates));rng.shuffle(candidates)
        for q in candidates:
            add(q,q,'Copy')
            if len(items)==count:break
    elif rule in ('addition','subtraction','mixed'):
        lo,hi=a.get('min'),a.get('max')
        if type(lo) is not int or type(hi) is not int or not 0<=lo<=hi<=100000:raise ValueError('Choose integer range 0–100000, min ≤ max.')
        for _ in range(max(5000,100*count)):
            x,y=rng.randint(lo,hi),rng.randint(lo,hi)
            op=rng.choice(('+','-')) if rule=='mixed' else '+' if rule=='addition' else '-'
            add(f'{x} {op} {y} =',str(x+y if op=='+' else x-y),'Arithmetic')
            if len(items)==count:break
    else:raise ValueError('Choose addition, subtraction, mixed or exact copy.')
    if len(items)!=count:raise ValueError(f'Only {len(items)} eligible distinct prompts found; broaden the candidates or range.')
    return dict(title=a.get('title'),items=items,rule=dict(name=rule,seed=seed,count=count,min=a.get('min'),max=a.get('max')))

def manual(a):
    title=a.get('title');raw=a.get('text')
    if type(raw) is not str or len(raw.encode())>400000:raise ValueError('Exam input too large.')
    if a.get('format')=='json':
        parsed=json.loads(raw)
        if not isinstance(parsed,dict):raise ValueError('JSON object with items required.')
        return dict(title=title or parsed.get('title'),items=parsed.get('items'))
    items=[]
    for n,line in enumerate(raw.splitlines(),1):
        if not line.strip():continue
        parts=line.split('\t')
        if len(parts)!=3:raise ValueError(f'Line {n}: subject, prompt and expected answer separated by tabs.')
        sub,q,ans=parts;items.append(dict(subject=sub,prompt=q,answer=ans))
    return dict(title=title,items=items)

def summary(doc):
    return dict(title=doc['title'],items=len(doc['items']),subjects=dict(collections.Counter(x['subject'] for x in doc['items'])),sha256=sha(canon(doc)))

def handle(base,root,state,action,a):
    import companion as c, curriculum_policy as cp,live_control as lc,mobile_control as mc
    import run_control as rc,release_journal as rj,make_release_audit as mra,exam_catalog
    import mobile_sequence as seq
    state.mkdir(exist_ok=True,mode=0o700);path=state/'exam-draft.json'
    v=c.dispatch('draft',{},root,state)
    engine=mc.build_engine(root,state)
    if action=='exam-library':
        _,listed,_=cp.load_catalog(root)
        return dict(exams=[dict(id=f,label=Path(f).name,sha256=h,**{k:x for k,x in summary(dict(title=Path(f).stem,items=json.loads((root/f).read_bytes())['items'])).items() if k in ('items','subjects')}) for f,h in listed.items() if not cp.schema_problem((root/f).read_bytes(),f)],draft=summary(validate(json.loads(path.read_bytes()))) if path.is_file() else None)
    if action=='exam-draft':
        return dict(draft=validate(json.loads(path.read_bytes())) if path.is_file() else None)
    if action in ('exam-preview','exam-save-draft'):
        doc=a.get('doc') if action=='exam-save-draft' else generate(a,root,v) if a.get('mode')=='rng' else manual(a)
        check(doc,root,v)
        # RNG preview includes seed; the UI submits exact reviewed JSON rather than rerolling.
        token=sha(canon(doc))
        if action=='exam-save-draft':
            if a.get('approval')!=token:raise ValueError('Exam preview changed; review again.')
            c.atomic(path,doc);return summary(doc)
        return dict(doc=doc,approval=token,**summary(doc))
    if action not in ('exam-seal-preview','exam-seal'):raise ValueError('Unknown exam authoring operation.')
    if not path.is_file():raise ValueError('Create and review a private exam draft first.')
    doc=check(json.loads(path.read_bytes()),root,v);cfg=engine.cfg();s=engine.status();ed=root/'z111/engine';run=Path(cfg['run_dir'])
    if s['running'] or s['unconfirmed'] or s['waiting_before_sleep'] is not None or s['stop_request'] or s['growth_pause'] or seq.status(base).get('armed'):raise ValueError('Hold the sequence and wait for an idle boundary before sealing.')
    if cfg.get('curriculum_file'):
        engine.exam_boundary()
        from mobile_exam import admin
        why=admin(root).evidence_problem(root)
        if why:raise ValueError(why)
    if rc.rollback_problem(run) or rj.pending(ed):raise ValueError('Resolve interrupted engine transaction first.')
    _,listed,cat=cp.load_catalog(root)
    data=(json.dumps(doc,ensure_ascii=False,indent=2)+'\n').encode()
    slug=re.sub(r'[^a-z0-9]+','-',doc['title'].lower()).strip('-')[:40] or 'exam'
    rel='z111/exam/sets/'+slug+'-'+sha(data)[:12]+'-exam.json'
    if rel in listed or (root/rel).exists():raise ValueError('This exact exam is already sealed.')
    evidence=engine.evidence(s)
    token=sha(canon(dict(doc=doc,config=evidence,catalog=cat,queue=v)))
    if action=='exam-seal-preview':return dict(approval=token,file=rel,**summary(doc))
    if a.get('confirm') is not True or a.get('approval')!=token:raise ValueError('Seal approval stale. Review again.')
    with rj.Lock(ed):
        if rj.recover(ed,root)!='clean' or engine.evidence()!=evidence or mc.busy(base):raise ValueError('State changed; review again.')
        # Append-only catalog and matching run digest in one journal. Historical schedules/digests unchanged.
        current=json.loads((root/cp.CATALOG_FILE).read_bytes())
        current['exams'].append(dict(file=rel,sha256=sha(data),added=mc.now(),added_by='Local owner'))
        cb=exam_catalog.catalog_bytes(current['exams'])
        files={rel:data,cp.CATALOG_FILE:cb}
        if cfg.get('curriculum_file'):
            cfg['sealed_catalog_sha256']=sha(cb)
            files['z111/engine/r12-run.json']=(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n').encode()
            files[mra.MANIFEST]=mra.manifest_bytes(ed,root,overrides=files)
        rj.publish(ed,root,files,allowed=set(files),new_only={rel})
    cp.load_catalog(root)
    if cfg.get('curriculum_file'):
        from mobile_exam import admin
        why=admin(root).evidence_problem(root)
        if why:raise ValueError('Sealed catalog published; exam evidence needs review: '+why)
    path.unlink()
    return dict(file=rel,sealed=True,**summary(doc))
