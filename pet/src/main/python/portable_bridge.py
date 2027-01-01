"""Standalone Android bridge, with local owner-gated manual launch."""
from pathlib import Path
import hashlib,json,os,sys,tempfile,zipfile,shutil,threading,fcntl,contextlib
_REQUEST_LOCK=threading.RLock()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def init(base):
    base=Path(base).resolve()
    root=base/'workspace';archive=base/'runtime.zip';expect=(base/'runtime.sha256').read_text().strip()
    if (base/'android-state-transaction.json').exists():raise ValueError('State transaction needs recovery before engine initialization.')
    if sha(archive)!=expect:raise ValueError('Packaged source integrity check failed.')
    if not root.exists():
        with tempfile.TemporaryDirectory(prefix='bootstrap-',dir=base) as temp:
            stage=Path(temp)/'workspace';stage.mkdir()
            with zipfile.ZipFile(archive) as z:
                for name in z.namelist():
                    p=Path(name)
                    if p.is_absolute() or '..' in p.parts:raise ValueError('Invalid asset path.')
                    if z.getinfo(name).is_dir():continue
                    dest=stage/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(name))
            p=stage/'z111/engine/r12-run.json'
            cfg=json.loads(p.read_bytes())
            cfg.update(run_id='zeddybase',run_dir=str(root/'runs/zeddybase'),resource_name='zeddybase',lessons=0,stop_at=0,curriculum_file='',curriculum_sha256='',sets=[],g1_exams=[],lineage=[])
            p.write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n')
            (stage/'runs').mkdir()
            sp=stage/'z111/engine/z111-settings.json';st=json.loads(sp.read_bytes())
            st.update(seed=0,share_mode='owner',stop_share=.5,space_share=.055,watch_keys=[],changes=[],revision='zeddybase-seed0-portable-template',set_by='Zed: approved Seed 0 settings, unreleased',meaning='Portable clean template; no inherited state.')
            sp.write_text(json.dumps(st,ensure_ascii=False,indent=2)+'\n')
            (stage/'portable-origin.json').write_text(json.dumps(dict(payload_sha256=expect,training_enabled=False),indent=2))
            stage.rename(root)
    if json.loads((root/'portable-origin.json').read_bytes())['payload_sha256']!=expect:raise ValueError('Existing workspace requires reviewed migration.')
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if (name.startswith(('z111/engine/','src/core/','bridge/','z111/exam/')) and name.endswith('.py')):
                f=root/name
                if f.is_symlink() or hashlib.sha256(z.read(name)).hexdigest()!=sha(f):raise ValueError('Immutable packaged code changed.')
    for p in reversed([str(root/'bridge'),str(root/'z111/engine'),str(root)]):
        if p not in sys.path:sys.path.insert(0,p)
    # Template path relocation changes the manifest. Generate exactly once from the
    # verified source archive; later mismatches are refusals, never silently resealed.
    import make_release_audit as mra
    import settings_policy as sp
    st=json.loads((root/'z111/engine/z111-settings.json').read_bytes());sp.validate(st)
    marker=root/'portable-initialized.json';manifest=root/mra.MANIFEST
    if not marker.exists():
        manifest.write_bytes(mra.manifest_bytes(root/'z111/engine',root))
        marker.write_text(json.dumps(dict(manifest_sha=sha(manifest),payload_sha256=expect)))
    else:
        saved=json.loads(marker.read_bytes())
        if saved['payload_sha256']!=expect or manifest.read_bytes()!=mra.manifest_bytes(root/'z111/engine',root):raise ValueError('Portable template integrity changed; held for review.')

    return root
@contextlib.contextmanager
def api_lock(base):
    with _REQUEST_LOCK:
        with (Path(base)/'android-api.lock').open('a') as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            yield
def reset_modules(root):
    import mobile_control as mc
    root=Path(root).resolve()
    # Restore the base class first even if a loader retains the live_control
    # module under an alternate path (Android /proc/<pid>/root alias).
    lc=sys.modules.get('live_control')
    if lc is not None and hasattr(mc,'BASE_ENGINE'):lc.Engine=mc.BASE_ENGINE
    for name,mod in list(sys.modules.items()):
        file=getattr(mod,'__file__',None)
        if file and Path(file).resolve().is_relative_to(root):sys.modules.pop(name,None)
    if hasattr(mc,'BASE_ENGINE'):del mc.BASE_ENGINE
def request(base,action,args):
    with api_lock(base):
        try:
            import mobile_backup as mb
            if mb.recover(base):reset_modules(Path(base).resolve()/'workspace')
            return _request(base,action,args)
        except Exception as e:return json.dumps(dict(ok=False,error=str(e)),ensure_ascii=False)
def _request(base,action,args):
    try:
        base=Path(base).resolve();root=init(base);a=json.loads(args)
        if not isinstance(a,dict):raise ValueError('Invalid arguments.')
        if action in ('limits-get','limits-set'):
            import answer_limits
            return json.dumps(dict(ok=True,data=answer_limits.handle(base,root,action,a)))
        if action in ('hardware-get','hardware-set'):
            import mobile_hardware as hw
            result=hw.get(base) if action=='hardware-get' else hw.save(base,a)
            return json.dumps(dict(ok=True,data=result),ensure_ascii=False)
        if action in ('appearance-get','appearance-set','wipe-preview','wipe-confirm'):
            import mobile_preferences as mp
            if action=='appearance-get':result=mp.appearance(base)
            elif action=='appearance-set':result=mp.save(base,root,a)
            elif action=='wipe-preview':result=mp.preview(base,root)
            else:result=mp.authorize(base,root,a)
            return json.dumps(dict(ok=True,data=result),ensure_ascii=False)
        if action=='scan-create':
            import mobile_observatory as mo
            return json.dumps(dict(ok=True,data=mo.create(base,root,a.get("include_answers",False))),ensure_ascii=False)
        if action in ('backup-create','backup-preview','backup-restore'):
            import mobile_backup as mb
            if action=='backup-create':result=mb.create(base,root)
            elif action=='backup-preview':result=mb.restore_preview(base,root)
            else:
                result=mb.restore(base,root,a.get('approval'),a.get('confirm'))
                reset_modules(root)
            return json.dumps(dict(ok=True,data=result),ensure_ascii=False)
        if action.startswith('assistant-'):
            import assistant_port as ap
            handlers={'assistant-status':ap.info,'assistant-start':lambda:ap.start(base),'assistant-stop':ap.stop,'assistant-proposal':ap.proposal,'assistant-clear':ap.clear}
            if action not in handlers:raise ValueError('Unknown assistant action.')
            return json.dumps(dict(ok=True,data=handlers[action]()))
        import numpy as np
        import curriculum_policy as cp
        import companion as c
        import mobile_control as mc
        import live_control as lc
        if not hasattr(mc,'BASE_ENGINE'):mc.BASE_ENGINE=lc.Engine
        lc.Engine=mc.build_engine
        import mobile_sequence as seq
        def snapshot(root,state_dir=None):
            engine=mc.build_engine(root,state_dir or base/'companion');cfg=engine.cfg();st=engine.settings();v=engine.status()
            import exchange as ex
            timeline=ex.checkpoint_reports(root,cfg);j=v['last_save'];released=bool(cfg.get('curriculum_file'))
            weights=sleeps=0
            if j is not None:
                marker=ex.load(Path(cfg['run_dir'])/f'joint-{j:05d}.json')
                with np.load(Path(cfg['run_dir'])/marker['checkpoint'],allow_pickle=False) as z:
                    meta=json.loads(str(z['meta'].item()));weights=sum(k.startswith(('d:','i:','r:','o:')) for k in z.files);sleeps=meta.get('sleep_cycles',0)
            import settings_policy as sp
            # View only: engine-owned settings and journal, not the historical source template.
            policy=ex.load(root/'z111/engine/settings-policy.json')
            keys=list(policy['runtime_settable'])+list(policy['birth_locked'])+list(policy['policy_fixed'])
            current={k:st[k] for k in keys if k in st}
            changes=[]
            for change in reversed(st.get('changes',[])):
                if change.get('name') not in keys:continue
                record={k:change[k] for k in ('name','old','new','time','at_save') if k in change}
                changes.append(record)
                if len(changes)>=10:break
            review=dict(current=current,recent_changes=changes,total_recorded_changes=len(st.get('changes',[])),scope='engine settings journal; newest first')
            draft_file=(state_dir or base/'companion')/'draft.json'
            hatched=released or j is not None or (draft_file.is_file() and bool(json.loads(draft_file.read_bytes()).get('hatched')))
            completion=mc.completion_status(root,cfg,v)
            import guided
            eta=guided.estimate(cfg['run_dir'],j,cfg['stop_at'],v['running'])
            sleeping=False
            if v['running'] and j is not None:
                trace=Path(cfg['run_dir'])/'sleep-xray.jsonl'
                if trace.exists():
                    try:
                        with trace.open('rb') as fp:
                            fp.seek(max(0,trace.stat().st_size-65536))
                            sleeping=json.loads(fp.read().splitlines()[-1]).get('step',0)>j
                    except (ValueError,OSError,IndexError):pass
            return dict(estimate=eta,sleeping=sleeping,hatched=hatched,run=cfg['run_id'],seed=st['seed'] if released else None,planned_seed=0,unborn=j is None,released=released,
                lessons=cfg['lessons'],saved=j,running=v['running'],unconfirmed=v['unconfirmed'],waiting_sleep=v['waiting_before_sleep'],
                worker_active=v['worker_active'],launch_pending=v['launch_pending'],trainer_confirmed=v['trainer_confirmed'],**completion,
                presleep_pause=v['presleep_pause'],growth_pause=bool(v['growth_pause']),stop_waiting=bool(v['stop_request']),stop_at=cfg['stop_at'],
                share_mode=st['share_mode'],stop_share=st['stop_share'] if released else None,space_share=st['space_share'] if released else None,
                planned_stop=.5,planned_space=.055,settings_review=review,sleeps=sleeps,weights=weights,appearance=__import__('mobile_preferences').appearance(base),training_enabled=engine.available('launch'),
                control_enabled=engine.available('control'),release_enabled=engine.available('release'),developer_enabled=engine.available('developer'),
                manual_controls_available=mc.FINAL_LAUNCH_APPROVED,hold_reason='Final Android launch authorization is closed.' if not mc.FINAL_LAUNCH_APPROVED else ('Owner controls authorized.' if engine.available('launch') else 'Local owner authorization required.'),last_launch_result=mc.load(base/'android-last-result.json') if (base/'android-last-result.json').is_file() else None,sequence=seq.status(base),reference_available=False,runtime='embedded CPython',python=sys.version.split()[0],numpy=np.__version__)
        c.ROOT=root;c.STATE=base/'companion';c.snapshot=snapshot
        if action=='draft-manage':
            import draft_tools
            return json.dumps(dict(ok=True,data=draft_tools.apply(root,c.STATE,a)),ensure_ascii=False)
        if action in ('guided-preview','guided-queue'):
            import guided
            return json.dumps(dict(ok=True,data=guided.handle(base,root,c.STATE,action,a)),ensure_ascii=False)
        if action.startswith('sequence-'):
            import mobile_sequence as seq
            if action=='sequence-status':result=seq.status(base)
            elif action=='sequence-preview':result=seq.preview(root,c.STATE)
            elif action=='sequence-arm':result=seq.arm(root,c.STATE,a.get('approval'))
            elif action=='sequence-hold':result=seq.hold(base)
            else:raise ValueError('Unknown sequence action.')
            return json.dumps(dict(ok=True,data=result),ensure_ascii=False)
        if action=='current-set':
            engine=mc.build_engine(root,c.STATE);cfg=engine.cfg()
            if not cfg.get('curriculum_file'):raise ValueError('No released set.')
            rows=c.load(root/cfg['curriculum_file']);current=cfg['sets'][-1]
            return json.dumps(dict(ok=True,data=dict(rows=rows[current['start']-1:current['end']],exam=current.get('exam'))),ensure_ascii=False)
        if action=='hatch':
            if a.get('confirm') is not True:raise ValueError('Confirm hatching a zero-weight Zeddy.')
            c.STATE.mkdir(exist_ok=True,mode=0o700)
            with (c.STATE/'draft.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX)
                p=c.STATE/'draft.json';v=c.load(p) if p.is_file() else dict(rows=[],developer=False,title='My next set')
                v['hatched']=True;c.atomic(p,v)
            return json.dumps(dict(ok=True,data=dict(hatched=True,training_started=False)))
        if action in ('exam-library','exam-draft','exam-preview','exam-save-draft','exam-seal-preview','exam-seal'):
            import mobile_exam_builder as eb
            return json.dumps(dict(ok=True,data=eb.handle(base,root,c.STATE,action,a)),ensure_ascii=False)
        if action=='birth-prepare':
            # The exact approved Set 1 may be queued, but never released or launched by preparation.
            import queue_plan as qp
            engine=mc.build_engine(root,c.STATE);cfg=engine.cfg();st=engine.status()
            if cfg.get('curriculum_file') or st.get('last_save') is not None or st.get('running') or st.get('unconfirmed'):
                raise ValueError('Birth preparation is only for an untouched, unreleased Zeddy.')
            rows=c.preview(root);v=c.dispatch('draft',{},root,c.STATE);q=qp.queue(v)
            if q:
                if q[0].get('rows')!=rows or qp.info(v,root)['stale']:raise ValueError('Existing queue is different. Review it in Workshop first.')
                return json.dumps(dict(ok=True,data=dict(ready=True,lessons=100,sha256=qp.digest(rows),released=False,training_started=False)))
            if v['rows'] and v['rows']!=rows:raise ValueError('Existing draft is different. Archive or review it in Workshop first.')
            if not v['rows']:c.dispatch('draft-first',{},root,c.STATE)
            check=c.dispatch('queue-preview',{},root,c.STATE)
            c.dispatch('queue-add',dict(approved_sha256=check['sha256']),root,c.STATE)
            return json.dumps(dict(ok=True,data=dict(ready=True,lessons=100,sha256=qp.digest(rows),released=False,training_started=False)))
        if action=='owner-authorize':
            if not mc.FINAL_LAUNCH_APPROVED or a.get('confirm') is not True:raise ValueError('Owner launch gate remains closed.')
            import time
            c.STATE.mkdir(exist_ok=True,mode=0o700)
            f=c.STATE/lc.GATE
            c.atomic(f,dict(schema='zeddy-app-authorization-v1',app=lc.APP_VERSION,run='zeddybase',engine_commit=mc.ENGINE_ORIGIN,
                expires_unix=time.time()+8*3600,permissions=['launch','control','release','developer']))
            return json.dumps(dict(ok=True,data=dict(authorized=True)))
        if action=='cancel-launch':
            if a.get('confirm') is not True:raise ValueError('Local confirmation required.')
            mc.cancel_pending(base);return json.dumps(dict(ok=True,data=dict(cancelled=True)))
        if action.startswith('rollback-') or action in ('exam-recovery-preview','exam-recover'):
            import mobile_transactions as mt
            result=mt.request(base,root,c.STATE,action,a)
            return json.dumps(dict(ok=True,data=result),ensure_ascii=False)

        allow={'status','first-preview','run-report','draft','draft-add','draft-delete','draft-first','draft-check','developer','draft-export','import-check','draft-import','generate-check','draft-generate','queue-info','queue-preview','queue-add','queue-check','queue-get','queue-export','queue-remove','queue-move','queue-mode','queue-hold','queue-assign-exam','engine-exams','engine-boundary','engine-preview','engine-execute','release-preview','release-execute','brain','talk'}
        if action=='basic-preview':
            import guided,exchange,queue_plan
            draft=c.dispatch('draft',{},root,c.STATE)
            used=exchange.history(root)+draft['rows']+[row for pack in queue_plan.queue(draft) for row in pack['rows']]
            blocked={r[1] for r in used}|set(cp.load_catalog(root)[0])
            rows=guided.basics(a['count'],a['seed'],blocked,a['subject'])
            return json.dumps(dict(ok=True,data=dict(markdown=exchange.pack_md(rows))))
        if action.startswith('xray-') or action in ('brain','talk'):
            if action in ('talk','xray-answers'):
                import answer_limits
                answer_limits.configure(base,root)
            import mobile_xray as xr
            return json.dumps(dict(ok=True,data=xr.inspect(root,'xray-brain' if action=='brain' else action,a)),ensure_ascii=False,allow_nan=False)
        if action=='runtime-selfcheck':
            # No training: actual math/serialization import only.
            import trainer_candidate as tc,ssl,sqlite3,zlib
            tc.verify_release_integrity();t=tc.Trainer()
            return json.dumps(dict(ok=True,data=dict(python=sys.version.split()[0],numpy=np.__version__,weights=len(t.model.params),step=t.meta['step'],seed=t.meta['seed'],engine_modules=True,openssl=ssl.OPENSSL_VERSION,sqlite=sqlite3.sqlite_version,zlib=zlib.ZLIB_RUNTIME_VERSION,character_banks=len(list((root/'z111/curriculum/reference').glob('*.json'))),sealed_catalog=len(cp.load_catalog(root)[1]))))
        if action not in allow:raise ValueError('Operation held until standalone engine controls are audited. No training permitted.')
        result=c.dispatch(action,a,root,c.STATE)
        if action=='run-report':
            import queue_plan as qp
            current=snapshot(root,c.STATE);draft=c.dispatch('draft',{},root,c.STATE);q=qp.queue(draft)
            info=qp.info(draft,root)
            extra=dict(app='MyZeddy',version='0.2.9',model='Zeddy',manual_controls_available=mc.FINAL_LAUNCH_APPROVED,first_set_ready=bool(q and not info['stale'] and q[0].get('exam_file')),queue=info,automatic_progression_enabled=seq.SEQUENCE_READY)
            import mobile_hardware as hw
            extra['hardware']=hw.get(base)
            extra['next_action']='Hatch when ready, choose any reviewed set and sealed exam, release locally, then separately confirm Start.' if current['unborn'] and not current['released'] else ('Confirm Start in MyZeddy when ready.' if current['unborn'] else 'Review committed checkpoint and intervention status.')
            result['markdown']+='\n## Application handoff\n\n```json\n'+json.dumps(extra,ensure_ascii=False,indent=2)+'\n```\n'
        if seq.status(base).get('armed') and (action in ('queue-add','queue-remove','queue-move','queue-assign-exam','queue-mode','queue-hold') or
                (action=='engine-execute' and a.get('action')!='start')):
            seq.hold(base,'Owner changed queue or intervened.')
        return json.dumps(dict(ok=True,data=result),ensure_ascii=False)
    except Exception as e:return json.dumps(dict(ok=False,error=str(e)),ensure_ascii=False)
