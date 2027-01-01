"""Local-only backup/restore. Exact signed payload, no executable imports from incoming archive.
State swaps are durable, roll-forward transactions; previous state is retained, never deleted.
"""
from pathlib import Path,PurePosixPath
import os,json,hashlib,zipfile,stat,uuid,shutil,tempfile,re
MAX_BYTES=2*1024**3
MAX_FILES=30000
MUTABLE={'z111/engine/r12-run.json','z111/engine/z111-settings.json','z111/engine/release-audit.json','z111/exam/sealed-catalog.json','z111/curriculum/accepted-answers.json'}
JOURNAL='android-state-transaction.json'
SLOTS=('workspace','companion','runtime.zip','runtime.sha256')
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def fsync(p):
    fd=os.open(p,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def write(p,b):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        f.write(b);f.flush();os.fsync(f.fileno());name=f.name
    os.replace(name,p);fsync(p.parent)
def safe(n):
    if not isinstance(n,str) or len(n)>1024 or '\\' in n or '\0' in n:return False
    p=PurePosixPath(n);return not p.is_absolute() and p.as_posix()==n and all(x not in ('','.','..') for x in p.parts)
def files(path):
    path=Path(path)
    for p in sorted(path.rglob('*')):
        if p.is_symlink():raise ValueError('Symbolic links are not permitted in a backup or state swap.')
        if p.is_dir():continue
        if not p.is_file():raise ValueError('Unexpected nonregular file.')
        rel=p.relative_to(path).as_posix()
        if not safe(rel):raise ValueError('Unsafe state member.')
        if '__pycache__' in p.parts or rel.endswith(('.pyc','.lock')):continue
        yield rel,p
def fingerprint(p):
    p=Path(p)
    if p.is_symlink():raise ValueError('State slot is a symbolic link.')
    if not p.exists():return None
    return ('file:'+sha(p)) if p.is_file() else ('dir:'+digest({n:sha(f) for n,f in files(p)}))
def idle(base,root):
    import mobile_control as mc,run_control as rc,release_journal as rj
    from mobile_sequence import status
    base=Path(base);root=Path(root);cfg=json.loads((root/'z111/engine/r12-run.json').read_bytes());rd=Path(cfg['run_dir'])
    if mc.busy(base) or (base/mc.TICKET).exists() or status(base).get('armed'):raise ValueError('Stop the worker, cancel pending launch and hold the sequence first.')
    if rj.pending(root/'z111/engine') or rc.rollback_problem(rd):raise ValueError('Resolve unfinished engine transactions before backup or restore.')
def entries(root,companion):
    out={f'workspace/{n}':p for n,p in files(root)}
    for name in ('draft.json','appearance.json','exam-draft.json'):
        p=companion/name
        if p.is_symlink():raise ValueError('Unsafe companion state.')
        if p.is_file():out['companion/'+name]=p
    if len(out)>MAX_FILES or sum(p.stat().st_size for p in out.values())>MAX_BYTES:raise ValueError('Backup exceeds this version’s size limit.')
    return out
def create(base,root):
    import release_journal as rj
    base=Path(base);root=Path(root);idle(base,root)
    with rj.Lock(root/'z111/engine',shared=True):
        idle(base,root);out=base/'backup-export.zip';tmp=base/('backup-'+uuid.uuid4().hex+'.tmp')
        ep=entries(root,base/'companion')
        meta=dict(schema='zeddybase-local-backup-v1',payload_sha256=(base/'runtime.sha256').read_text().strip(),source_root=str(root),
                  members={n:dict(sha256=sha(p),size=p.stat().st_size) for n,p in ep.items()})
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,allowZip64=True) as z:
            z.writestr('MANIFEST.json',canonical(meta))
            for n,p in ep.items():z.write(p,n)
        with tmp.open('rb') as f:os.fsync(f.fileno())
        os.replace(tmp,out);fsync(base)
        verify_archive(out)
        return dict(sha256=sha(out),filename='MyZeddy-backup-'+uuid.uuid4().hex[:12]+'.zip',bytes=out.stat().st_size,files=len(ep))
def verify_archive(p,stage=None):
    with zipfile.ZipFile(p) as z:
        infos=z.infolist();names=[x.filename for x in infos]
        if len(names)>MAX_FILES+1 or len(names)!=len(set(names)) or 'MANIFEST.json' not in names:raise ValueError('Invalid or duplicate backup members.')
        if any(not safe(x.filename) or x.is_dir() or stat.S_ISLNK(x.external_attr>>16) or x.flag_bits&1 for x in infos):raise ValueError('Unsafe archive member.')
        if sum(x.file_size for x in infos)>MAX_BYTES or z.getinfo('MANIFEST.json').file_size>16*1024*1024:raise ValueError('Backup too large.')
        m=json.loads(z.read('MANIFEST.json'))
        if m.get('schema')!='zeddybase-local-backup-v1' or not isinstance(m.get('source_root'),str) or not isinstance(m.get('members'),dict) or set(names)!={'MANIFEST.json',*m['members']}:raise ValueError('Backup manifest does not match members.')
        for n,e in m['members'].items():
            if not(n.startswith('workspace/') or n in ('companion/draft.json','companion/appearance.json','companion/exam-draft.json')) or type(e.get('size')) is not int or z.getinfo(n).file_size!=e['size']:raise ValueError('Unexpected backup member.')
            h=hashlib.sha256();dest=(Path(stage)/n) if stage else None
            if dest:dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open(n) as src:
                if dest:
                    with dest.open('xb') as f:
                        for b in iter(lambda:src.read(1024*1024),b''):h.update(b);f.write(b)
                        f.flush();os.fsync(f.fileno())
                else:
                    for b in iter(lambda:src.read(1024*1024),b''):h.update(b)
            if h.hexdigest()!=e.get('sha256'):raise ValueError('Backup member digest mismatch.')
    return m
def asset_members(archive):
    with zipfile.ZipFile(archive) as z:return {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if not z.getinfo(n).is_dir()}
def check_tree(root,archive,source_root):
    import settings_policy as sp,curriculum_policy as cp,make_release_audit as mra,rollback as rb,run_control as rc,release_journal as rj
    root=Path(root);expected=asset_members(archive);actual=dict(files(root))
    for n,h in expected.items():
        if n not in actual:raise ValueError('Backup missing a packaged file.')
        if n not in MUTABLE and sha(actual[n])!=h:raise ValueError('Backup contains changed packaged code or immutable data.')
    for n,p in actual.items():
        if n in expected or n in ('portable-origin.json','portable-initialized.json'):continue
        if (n.startswith(('runs/','records/','z111/curriculum/plans/')) or (n.startswith('z111/exam/sets/') and n.endswith('-exam.json'))) and p.suffix not in ('.py','.pyc','.so','.sh','.jar','.dex'):continue
        raise ValueError('Unexpected non-state member: '+n[:120])
    cfg=json.loads((root/'z111/engine/r12-run.json').read_bytes());st=json.loads((root/'z111/engine/z111-settings.json').read_bytes())
    if cfg.get('run_id')!='zeddybase' or cfg.get('run_dir')!=str(Path(source_root)/'runs/zeddybase') or cfg.get('birth_from'):raise ValueError('Backup run identity invalid.')
    sp.validate(st,json.loads((root/'z111/engine/settings-policy.json').read_bytes()))
    audit=json.loads((root/mra.MANIFEST).read_bytes());want=json.loads(mra.manifest_bytes(root/'z111/engine',root))
    want['dependency_sha256']={str(Path(source_root)/Path(k).relative_to(root)):h for k,h in want['dependency_sha256'].items()}
    if audit!=want:raise ValueError('Backup release manifest mismatch.')
    catalog=json.loads((root/cp.CATALOG_FILE).read_bytes())
    for e in catalog['exams']:
        f=e.get('file')
        if not safe(f) or f not in actual or not f.startswith(('z111/exam/','z111/curriculum/')) or not f.endswith('-exam.json'):raise ValueError('Invalid catalog member in backup.')
    _,listed,cat=cp.load_catalog(root)
    lessons=cfg.get('lessons');rel=cfg.get('curriculum_file')
    if rel:
        if not safe(rel) or not rel.startswith('z111/curriculum/plans/'):raise ValueError('Backup plan path invalid.')
        rows=json.loads((root/rel).read_bytes())
        if len(rows)!=lessons or hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()!=cfg.get('curriculum_sha256') or cfg.get('sealed_catalog_sha256')!=cat:raise ValueError('Backup plan or exam identity invalid.')
        cp.validate(rows,root,cfg['g1_exams'])
    elif lessons!=0 or cfg.get('sets') or cfg.get('g1_exams'):raise ValueError('Invalid unreleased run.')
    rd=root/'runs/zeddybase'
    if rj.pending(root/'z111/engine') or rc.rollback_problem(rd):raise ValueError('Backup has unfinished engine transactions.')
    steps=rc.joint_steps(rd);tip=None
    if steps:
        c=rb.chain(rd);tip=c[-1]['step']
        if not rel or tip>lessons:raise ValueError('Checkpoint beyond released plan.')
        for x in c:
            md=rb.save_meta(rd,x['step'])
            if md.get('step')!=x['step'] or md.get('seed')!=st.get('seed'):raise ValueError('Checkpoint identity invalid.')
            dh=md.get('data_hash')
            if dh!=cfg['curriculum_sha256'] and not any(l['sha256']==dh and x['step']<=l['lessons_kept'] for l in cfg.get('lineage',[])):raise ValueError('Checkpoint has foreign curriculum.')
    return dict(seed=st['seed'],lessons=lessons,save=tip,released=bool(rel))
def relocate(root,dest,payload):
    import make_release_audit as mra
    root=Path(root);dest=Path(dest);p=root/'z111/engine/r12-run.json';cfg=json.loads(p.read_bytes());cfg['run_dir']=str(dest/'runs/zeddybase')
    write(p,(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n').encode())
    a=json.loads(mra.manifest_bytes(root/'z111/engine',root))
    a['dependency_sha256']={str(dest/Path(k).relative_to(root)):v for k,v in a['dependency_sha256'].items()}
    data=(json.dumps(a,indent=2)+'\n').encode();write(root/mra.MANIFEST,data)
    write(root/'portable-origin.json',canonical(dict(payload_sha256=payload,training_enabled=False)))
    write(root/'portable-initialized.json',canonical(dict(payload_sha256=payload,manifest_sha=hashlib.sha256(data).hexdigest())))
def new_archive(base):
    d=Path(base)/'state-archives'/uuid.uuid4().hex;d.mkdir(parents=True,exist_ok=False);fsync(d.parent);return d
def prepare(base,d,slots):
    base=Path(base);d=Path(d)
    if (base/JOURNAL).exists():raise ValueError('Existing state transaction must recover first.')
    j=dict(schema='zeddybase-state-swap-v1',id=d.name,slots={n:dict(old=fingerprint(base/n),new=fingerprint(d/('new-'+n))) for n in slots})
    if any(v['new'] is None for v in j['slots'].values()):raise ValueError('Incomplete staged state.')
    # Synchronize staged directory entries before durable journal.
    for p in sorted(d.rglob('*'),key=lambda p:len(p.parts),reverse=True):
        if p.is_dir():fsync(p)
        elif p.is_file():
            with p.open('rb') as f:os.fsync(f.fileno())
    fsync(d);write(base/JOURNAL,canonical(j));return recover(base)
def recover(base):
    base=Path(base);jp=base/JOURNAL
    if not jp.exists():return None
    j=json.loads(jp.read_bytes())
    if j.get('schema')!='zeddybase-state-swap-v1' or not re.fullmatch('[0-9a-f]{32}',j.get('id','')) or not isinstance(j.get('slots'),dict) or not j['slots'] or not set(j['slots'])<=set(SLOTS):raise ValueError('Unrecognized state transaction; no files changed.')
    d=base/'state-archives'/j['id']
    if d.is_symlink() or not d.is_dir():raise ValueError('Missing state transaction archive.')
    # Prevalidate every slot before any rename. Crash states are uniquely distinguished by old/new file locations.
    for n,v in j['slots'].items():
        cur,old,new=(fingerprint(x) for x in (base/n,d/('old-'+n),d/('new-'+n)))
        first=(cur==v['old'] and old is None and new==v['new'])
        middle=(cur is None and old==v['old'] and new==v['new'])
        done=(cur==v['new'] and old==v['old'] and new is None)
        if not(first or middle or done):raise ValueError('State transaction has changed or missing data: '+n)
    for n,v in j['slots'].items():
        current=base/n;old=d/('old-'+n);new=d/('new-'+n)
        if new.exists():
            if current.exists() and not old.exists():os.rename(current,old);fsync(base);fsync(d)
            os.rename(new,current);fsync(base);fsync(d)
        if fingerprint(current)!=v['new']:raise ValueError('State swap verification failed.')
    write(d/'COMMITTED.json',canonical(j));jp.unlink();fsync(base);return dict(archive=d.name,restored=True)
def restore_preview(base,root):
    base=Path(base);root=Path(root);idle(base,root);p=base/'backup-import.zip'
    with tempfile.TemporaryDirectory(prefix='restore-preview-',dir=base) as temp:
        stage=Path(temp);m=verify_archive(p,stage);(stage/'workspace/runs').mkdir(exist_ok=True);info=check_tree(stage/'workspace',base/'runtime.zip',m['source_root'])
        v=json.loads((stage/'workspace/portable-origin.json').read_bytes())
        if m['payload_sha256']!=(base/'runtime.sha256').read_text().strip() or v.get('payload_sha256')!=m['payload_sha256']:raise ValueError('Backup requires its matching engine payload; use the corresponding release.')
        import queue_plan as qp
        if (stage/'companion/draft.json').exists():
            draft=json.loads((stage/'companion/draft.json').read_bytes())
            qp.queue(draft)
        if (stage/'companion/appearance.json').exists():
            from mobile_preferences import validate
            validate(json.loads((stage/'companion/appearance.json').read_bytes()))
        current={n:fingerprint(base/n) for n in ('workspace','companion')}
        return dict(**info,sha256=sha(p),approval=digest(dict(backup=sha(p),current=current)),private=True)
def restore(base,root,approval,confirm):
    base=Path(base);root=Path(root)
    if confirm is not True:raise ValueError('Explicit confirmation required.')
    info=restore_preview(base,root)
    if approval!=info['approval']:raise ValueError('Backup review stale; review again.')
    d=new_archive(base)
    with tempfile.TemporaryDirectory(dir=d) as temp:
        stage=Path(temp);m=verify_archive(base/'backup-import.zip',stage)
        if sha(base/'backup-import.zip')!=info['sha256']:raise ValueError('Backup changed.')
        (stage/'workspace/runs').mkdir(exist_ok=True);(stage/'companion').mkdir(exist_ok=True)
        check_tree(stage/'workspace',base/'runtime.zip',m['source_root'])
        relocate(stage/'workspace',root,m['payload_sha256'])
        if (stage/'companion/appearance.json').exists():
            from mobile_preferences import validate
            validate(json.loads((stage/'companion/appearance.json').read_bytes()))
        draft=stage/'companion/draft.json'
        if draft.exists():
            v=json.loads(draft.read_bytes());v['queue_held']=True;v['queue_mode']='review';write(draft,canonical(v))
        os.rename(stage/'workspace',d/'new-workspace');os.rename(stage/'companion',d/'new-companion')
    import mobile_sequence as seq
    seq.hold(base,'Owner restored backup; manual review required.')
    return prepare(base,d,('workspace','companion'))

def migrate(base):
    """Only identical engine and curriculum bytes across a payload repackage are auto-migrated.
    Incompatible engines remain untouched until a version-specific migration is audited.
    """
    import sys
    from portable_bridge import api_lock
    base=Path(base).resolve();root=base/'workspace'
    with api_lock(base):
        recover(base)
        old=base/'runtime.zip';new=base/'runtime-next.zip';oldsum=(base/'runtime.sha256').read_text().strip();newsum=(base/'runtime-next.sha256').read_text().strip()
        if sha(old)!=oldsum or sha(new)!=newsum:raise ValueError('Migration payload digest mismatch.')
        old_members,new_members=asset_members(old),asset_members(new)
        delta={n:(old_members[n],new_members[n]) for n in old_members.keys()&new_members.keys() if old_members[n]!=new_members[n]}
        approved=[{'bridge/companion.py': ('1d677adef0fcbfefa4c865658ad19c60a508f7458d17278913c03057df45b23b', '56a24b88aeeb3f4d54578f764aaf28ae6a52905e74989e7bd8104a307cfa9029'), 'bridge/engine_release.py': ('dcf32598e21cf6c49c3d4b79e6467cc199fc6a0dd19af6fb3eb643793385530d', 'e8361ba9dd8e1d206df55eaf6bc0cbe578fac0982ab42a37140ae9193d76ac60'), 'bridge/exchange.py': ('da4c0b8e116d8472f89f94abf4bf5b6a2ad2b666981c3d26a4c75dc214e08e7b', 'f0ab75380d622636597ddb6a5f208f96529540917ec51e0fd02f337319bd1d51'), 'bridge/queue_plan.py': ('eeeda4b0d394c1639a2e5cac2e0eadc10140b19ccf3b8abbdef200d3e89f6fd6', 'e40b1b8704946f0b68b2c36f130d09874728c36ca67e217b7dec7ad0bdd7402a')}, {'bridge/companion.py': ('39c61a1f7b8b7eed1df35dd1071865ba0e3b51f358daf9a195d097873f2dd1af', '56a24b88aeeb3f4d54578f764aaf28ae6a52905e74989e7bd8104a307cfa9029'), 'bridge/exchange.py': ('da4c0b8e116d8472f89f94abf4bf5b6a2ad2b666981c3d26a4c75dc214e08e7b', 'f0ab75380d622636597ddb6a5f208f96529540917ec51e0fd02f337319bd1d51')}]
        approved.append({'z111/engine/approval_journal_candidate.py': ('26726dbeb5d59123ee174f49d5d959d8c421310b433aa9dc29481632c088ca8b', '63009ef5e8d740a6fe13de3046d509cf523af068a65a28fbbcf9ca3180c2939b'), 'z111/engine/governance_checkpoint.py': ('c09d807a64f65f8f611f27217b85f9f9826a824fc2513a727a0cb6d155ff5dae', '169b9b14fecd922e9b5a2a79ae25c483970bc425b2126509a7d41855aa78c686'), 'z111/engine/joint_commit.py': ('3bbdee0ce7e9b62714ff1362461603352b709eeb9d21fda3f8144188ed1388f0', 'ad94ca10f56f7a9ffd48ee96dfb0eade91bd74047bd563d801a36777cdc8e641'), 'z111/engine/trainer_candidate.py': ('f764b30621237323f8d60fd69f05274774590b8fd9e95d22789390274f64f05a', 'f126fb256ccc69a01ea5b9886b8cf3b19dda0c955db2f0161b992add4c4d5645')})
        # Reviewed exact 0.2.6 -> scoring-v2 payload, including three new diagnostic/test modules.
        reviewed_scoring_pair = (oldsum,newsum)==('19dc0a10c64b0d497ebf2a208b811c030a64c4197e330c4cdfabc54a1c919540','56c7d70d0aadb2415376c87eefcbabd3ea03ac6aa36250ba8895f8b273bc3dda')
        scoring_delta = {'z111/engine/behavior_audit.py': ('be865ed9ce7e0762d67c9d99cf5f6a89b6377ca7f388a111b9182c5666ab6a18', 'f77284e72b73404f5a9c4e3fe8321b6a1a2436e3174f17901b1d02bc4f32bca6'), 'z111/engine/byte_tracking.py': (None, '3e843f89ff510f4a59e1ea486a2a45ff0eb938ff5dbc45d956a98921f073961a'), 'z111/engine/connected_governance.py': ('dd17a08d75b83a26559be646537f76255c58d87b3d572e10409c3b8c3c914dc9', 'c6e69013f9d22fff2d48281366da81d24f2407bb9e8442cd02af58404480562f'), 'z111/engine/release-audit.json': ('216a331317a4bc862b7ba157d78b4fb0c8d3fd786cb85060f1c249501ca0fe03', 'a2ba5ccbcfbf82a0ad182ac6779903915429de3e061d60f879690b20539adf65'), 'z111/engine/reward_v2.py': ('efc402aa3b882e3e7024aa1c9e6bf7a61f9f8c0bf2e07c279332db39416a8728', 'ab05b451f969542f4c2ff37dec2209a4c63ba29e800c17012e3ca8eaa6d2ea58'), 'z111/engine/shared_pathways.py': (None, '34a9751915e3b17e7c2117f78df9fdb13d43b917ca5026c3e3145b5424d57824'), 'z111/engine/sleep_transaction.py': ('8cdb3992b4d5ec180853ff31a7d46374efd68307ea66fa4bbee898bbffad4a2f', '2313e2eeb4ad908da6e9e52aba9dbf69b3bb004c5bde96403213d5e5ce3d8d2e'), 'z111/engine/test_byte_tracking.py': (None, '198237e143c1d0581fbe34b5d25788ac1ab3fdc34e6c750808b92f5d79163a30'), 'z111/engine/test_reward_v2.py': ('fca63df6b51c01f939a02df0e3e5f08fa47120c08ec130c4ba52d3c227dc8afb', '3715ea1cbd6cecefe5ea69b27e998a4b50d4a615ae19822689db7071cce57a7f'), 'z111/engine/trainer_candidate.py': ('f126fb256ccc69a01ea5b9886b8cf3b19dda0c955db2f0161b992add4c4d5645', '1d2aec4381bf7db156c52b64eef6e4f24f4fcfb30ab565964d7ebc796be6b293'), 'z111/exam/exam_bytes.py': ('291dc5f9a9716641fa7dc3598ed6ec01d9e4f9bf5a3f5917079a1d0f599d7756', '4a4f558577dd4ad3ecdb27ac1b7c50579466d188e4ac8b12ced7a409b97b4c64')}
        actual_delta={n:(old_members.get(n),new_members.get(n)) for n in old_members.keys()|new_members.keys() if old_members.get(n)!=new_members.get(n)}
        if (oldsum,newsum)==('56c7d70d0aadb2415376c87eefcbabd3ea03ac6aa36250ba8895f8b273bc3dda','20b531965b6ce60a8b1c3ddc35281b37218c86a774fa1e1034ffb63e53b0a21b'):
            if set(actual_delta)!={'z111/engine/byte_tracking.py','z111/engine/completion_candidate.py'}:raise ValueError('Unexpected upgrade contents.')
            reviewed_scoring_pair=True
            scoring_delta=actual_delta
        unified = oldsum in ['56c7d70d0aadb2415376c87eefcbabd3ea03ac6aa36250ba8895f8b273bc3dda', '20b531965b6ce60a8b1c3ddc35281b37218c86a774fa1e1034ffb63e53b0a21b', 'ea9f5286a3dfbc4a7e602e09da56a3d564e3181743ffcbb427a75b587168401b'] and newsum=='b84db89c42b48ac8ed702b6db8cd07ce68015fc0cca9ac9350c52c5340852e86'
        if unified:
            reviewed_scoring_pair=True
            scoring_delta=actual_delta
        if reviewed_scoring_pair:
            if actual_delta!=scoring_delta:raise ValueError('Scoring migration member digest mismatch.')
        elif old_members.keys()!=new_members.keys() or (delta and delta not in approved):
            raise ValueError('Different engine or materials; reviewed version-specific migration required. Existing state preserved.')
        for n,h in asset_members(old).items():
            f=root/n
            if not f.is_file() or f.is_symlink() or (n not in MUTABLE and sha(f)!=h):raise ValueError('Existing immutable source changed.')
        for p in reversed([root/'bridge',root/'z111/engine',root]):
            if str(p) not in sys.path:sys.path.insert(0,str(p))
        idle(base,root)
        check_tree(root,old,str(root))
        d=new_archive(base);shutil.copytree(root,d/'new-workspace',ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.lock'))
        if unified:
            sub=d/'new-workspace/z111/engine'
            settings=sub/'z111-settings.json'
            st=json.loads(settings.read_bytes())
            with zipfile.ZipFile(new) as nz:policy=json.loads(nz.read('z111/engine/settings-policy.json'))
            if any(st.get(k)!=v for k,v in policy['policy_fixed'].items()):
                st.update(policy['policy_fixed'])
                st['changes'].append(dict(name='engine_upgrade',version='0.3.1',previous=oldsum))
                with zipfile.ZipFile(new) as nz:
                    template=json.loads(nz.read('z111/engine/z111-settings.json'))
                for k in ('memory_rule','reward_rule','share_rule','sleep_rule','revision','meaning'):st[k]=template[k]
                if st['share_mode']=='owner':
                    cfg=json.loads((sub/'r12-run.json').read_bytes())
                    rows=json.loads((d/'new-workspace'/cfg['curriculum_file']).read_bytes()) if cfg.get('curriculum_file') else []
                    from collections import Counter
                    counts=Counter(c for _,_,answer in rows for c in answer)
                    stop=min(.1,max(.02,max(counts.values(),default=0)/len(rows))) if rows else .1
                    if st['stop_share']==.5:st['stop_share']=stop
                    if st['space_share']==.055:st['space_share']=1.
                write(settings,canonical(st))
        (d/'new-companion').mkdir()
        with zipfile.ZipFile(new) as nz:
            for n in (actual_delta if reviewed_scoring_pair else delta):
                if n not in MUTABLE:write(d/'new-workspace'/n,nz.read(n))
        draft=base/'companion/draft.json'
        if draft.is_file():
            v=json.loads(draft.read_bytes());v['queue_held']=True;v['queue_mode']='review';write(d/'new-companion/draft.json',canonical(v))
        appearance=base/'companion/appearance.json'
        if appearance.is_file():
            from mobile_preferences import validate
            write(d/'new-companion/appearance.json',canonical(validate(json.loads(appearance.read_bytes()))))
        exam=base/'companion/exam-draft.json'
        if exam.is_file():write(d/'new-companion/exam-draft.json',exam.read_bytes())
        relocate(d/'new-workspace',root,newsum)
        if reviewed_scoring_pair:
            # Staged verification before publication: every historical state file stays byte-identical.
            protected=lambda r:{n:sha(p) for n,p in files(r) if n.startswith(('runs/','records/','z111/curriculum/','z111/exam/sets/'))}
            if protected(root)!=protected(d/'new-workspace'):raise ValueError('Migration changed protected training or exam history.')
            check_tree(d/'new-workspace',new,str(root))
        shutil.copyfile(new,d/'new-runtime.zip');shutil.copyfile(base/'runtime-next.sha256',d/'new-runtime.sha256')
        import mobile_sequence as seq
        seq.hold(base,'Compatible payload migration; manual review required.')
        result=prepare(base,d,SLOTS)
        from portable_bridge import reset_modules
        reset_modules(root)
        return result

def recover_provider(base):
    from portable_bridge import api_lock,reset_modules
    with api_lock(base):
        if recover(base):reset_modules(Path(base).resolve()/'workspace')
