"""Manual file exchange for the application. No release, training or network access."""
import datetime, hashlib, json, re, string
from pathlib import Path
import curriculum_policy as cp

SCHEMA='zeddy-lessons-v1'
MAX_MD=65536
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def parse_pack(text):
    if type(text) is not str or len(text.encode('utf-8'))>MAX_MD: raise ValueError('Markdown file must be UTF-8 and at most 64 KiB.')
    blocks=re.findall(r'^\s*```(?:zeddy-lessons|json)\s*\n(.*?)^\s*```\s*$',text,re.M|re.S)
    if len(blocks)!=1: raise ValueError('Use exactly one fenced JSON or zeddy-lessons block with the lesson pack schema.')
    raw=json.loads(blocks[0])
    if type(raw) is not dict or set(raw)!= {'schema','rows'} or raw['schema']!=SCHEMA: raise ValueError('Expected schema zeddy-lessons-v1 and rows.')
    rows=raw['rows']
    if not isinstance(rows,list) or not 1<=len(rows)<=100: raise ValueError('Import 1–100 lessons.')
    for i,r in enumerate(rows,1):
        cp.check_row(i,r)
        if len(r[1].encode())>4096 or len(r[2].encode())>4096: raise ValueError('Question or answer exceeds 4096 bytes.')
    return rows

def pack_md(rows):
    if not rows: raise ValueError('No draft lessons to export.')
    payload=json.dumps(dict(schema=SCHEMA,rows=rows),ensure_ascii=False,indent=2)
    md='# Zeddy lesson pack v1\n\nDraft only. Import and validate in Workshop before release. EOS is a learned target added by the engine, not a literal emoji.\n\n```json\n'+payload+'\n```\n'
    if len(md.encode())>MAX_MD: raise ValueError('Pack exceeds the 64 KiB import limit. Export smaller packets.')
    return md

def history(root):
    """Active line only: all published plans + original curriculum reference reserved for this line.
    The archived S26–28 lessons are not treated as Zeddybase learning history.
    """
    cfg=load(root/'z111/engine/r12-run.json')
    files=sorted((root/'z111/curriculum/plans').glob('*.json'))
    if cfg.get('curriculum_file'): files.append(root/cfg['curriculum_file'])
    first=root/'z111/curriculum/sets/set1.json'
    if first.exists(): files.append(first)
    out=[];seen=set()
    for f in dict.fromkeys(files):
        if not f.is_file() or f.is_symlink() or root.resolve() not in f.resolve().parents: raise ValueError('Invalid active plan history.')
        rows=load(f)
        if not isinstance(rows,list): raise ValueError('Invalid active plan history.')
        for i,row in enumerate(rows,1):
            cp.check_row(i,row)
            key=tuple(row)
            if key not in seen:out.append(row);seen.add(key)
    return out

def candidates(root,byte_group,style):
    chars=load(root/'z111/curriculum/reference/full-character-list.json')
    if byte_group not in ('all','1','2','3','4'): raise ValueError('Choose 1, 2, 3, 4 or all byte sizes.')
    if style not in ('plain','period','space-period'): raise ValueError('Unknown character-copy style.')
    suffix={'plain':'','period':'.','space-period':' .'}[style]
    kinds={1:'1b-solo',2:'stranger2-2b',3:'stranger-3b',4:'stranger-4b'}
    groups=('4','3','2','1') if byte_group=='all' else (byte_group,)
    for group in groups:
        for char in chars[group]:
            if type(char) is not str or len(char)!=1 or char.isspace() or len(char.encode())!=int(group):continue
            v=char+suffix
            yield [kinds[int(group)],v,v]

def generate(root,draft,count,byte_group,style,queued=()):
    if type(count) is not int or not 1<=count<=100 or count>100-len(draft): raise ValueError('Choose 1–100 new lessons within remaining set capacity.')
    old=history(root)+list(queued)
    # The approved future Set 1 is also reserved before birth.
    if not load(root/'z111/engine/r12-run.json').get('curriculum_file'):
        first=load(root/'z111/curriculum/sets/set1.json')
        for i,(k,q,a) in enumerate(first):
            suf='' if i<50 else '.' if i<90 else ' .';old.append([k,q+suf,a+suf])
    sealed,listed,_=cp.load_catalog(root)
    occupied={r[1] for r in old+draft}|sealed
    chosen=[]
    for row in candidates(root,byte_group,style):
        if row[1] in occupied:continue
        chosen.append(row);occupied.add(row[1])
        if len(chosen)==count:break
    if len(chosen)!=count: raise ValueError(f'Only {len(chosen)} unused eligible questions for this selection. Choose a smaller batch or another byte group.')
    cp.validate(old+draft+chosen,root)
    return chosen,dict(generated=len(chosen),exams_checked=len(listed),history_questions=len({r[1] for r in old}),strategy='new character copies, 4-to-1 order when mixed')

def checkpoint_reports(root,cfg):
    # Joint marker is authoritative; never read uncommitted trials or exam items.
    path=Path(cfg['run_dir'])
    if not path.is_dir():return []
    if path.name!=cfg['run_id'] or path.is_symlink():raise ValueError('Run identity invalid.')
    import numpy as np
    out=[];parent=None
    keep=('step','set','weights','width','loss','sleep_updates','intervene','steep_in_set','first_byte_right','bytes_right','exact','stop_hits','eos_hits','runaway','correct','loss_mean')
    for j in sorted(path.glob('joint-*.json')):
        if j.is_symlink():raise ValueError('Checkpoint marker cannot be a symlink.')
        m=load(j);step=m['step']
        if j.name!=f'joint-{step:05d}.json' or m.get('run_id')!=cfg['run_id'] or m.get('parent')!=parent or step!=(out[-1]['step']+25 if out else 0):raise ValueError('Checkpoint chain changed; retry report after integrity review.')
        for name,h in ((m['checkpoint'],m['neural_sha']),(m['governance'],m['governance_sha'])):
            f=path/name
            if Path(name).name!=name or f.is_symlink() or sha(f)!=h:raise ValueError('Committed file integrity check failed.')
        with np.load(path/m['checkpoint'],allow_pickle=False) as z:meta=json.loads(str(z['meta'].item()))
        if meta.get('step')!=step:raise ValueError('Checkpoint metadata step mismatch.')
        report=meta.get('mailbox_report',{})
        record={'step':step,'joint_sha256':sha(j),'neural_sha256':m['neural_sha'],'governance_sha256':m['governance_sha']}
        for k in keep:
            v=report.get(k)
            if type(v) in (int,float,bool) and (type(v)!=float or __import__('math').isfinite(v)): record[k]=v
        # Include numeric performance counters without exposing question/answer text, tags or arbitrary metadata.
        for k,v in report.items():
            if re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_]{0,50}',k) and type(v) in (int,float,bool) and (type(v)!=float or __import__('math').isfinite(v)):
                record[k]=v
        out.append(record);parent=record['joint_sha256']
    return out

def report_md(root,status,phase):
    if phase not in ('pre','during','post'):raise ValueError('Choose pre, during, or post run.')
    cfg=load(root/'z111/engine/r12-run.json')
    settings=load(root/'z111/engine/z111-settings.json')
    _,listed,cat=cp.load_catalog(root)
    checkpoints=checkpoint_reports(root,cfg)
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    body={'schema':'zeddy-run-report-v1','capture_utc':now,'requested_phase':phase,'observed_status':status,
          'plan_sha256':cfg.get('curriculum_sha256'),'catalog_sha256':cat,'sealed_exams_checked':len(listed),
          'settings':{k:settings[k] for k in ('share_mode','set_length','birth_fraction','birth_gradient_clip','birth_protection_sleeps') if k in settings},
          'checkpoints':checkpoints,'snapshot_scope':'committed checkpoints only; active/uncommitted trial data not exported'}
    if cfg.get('curriculum_file'):
        body['settings'].update({k:settings[k] for k in ('seed','stop_share','space_share')})
    data=json.dumps(body,ensure_ascii=False,indent=2,allow_nan=False)
    md='# Zeddybase run report — '+phase+'\n\nCaptured '+now+' (UTC). Phase is the user-selected report label; observed state is included below.\n\nNo sealed exam questions or answers, secrets, or raw checkpoints are included. Upload this Markdown to an assistant manually if you choose.\n\n```json\n'+data+'\n```\n'
    return dict(filename='Zeddybase-'+phase+'-'+now[:10]+'.md',markdown=md)
