"""Only invoked by the authorization-checked companion. Reuses engine release transaction."""
import json,sys,time,hashlib,copy
from pathlib import Path
def release(root,rows,entry,expected,birth,first_preview):
    import release_curriculum as rc, curriculum_policy as cp, settings_policy as sp, share_policy as shares
    import make_release_audit as mra, proc_match as pm, run_control as rn
    root=Path(root)
    if rc.REPO!=root:raise ValueError('Release module identity mismatch.')
    with rc.rj.Lock(rc.E):
        if rc.rj.recover(rc.E,root)!='clean':raise ValueError('Interrupted release recovered; review again.')
        cfg=json.loads((root/rc.RUN_FILE).read_bytes());st=json.loads((root/rc.SETTINGS_FILE).read_bytes())
        sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
        if sha(root/rc.RUN_FILE)!=expected['config_sha'] or sha(root/rc.SETTINGS_FILE)!=expected['settings_sha']:raise ValueError('Release state changed; review again.')
        if rc.training(cfg) or any(pm.scan(root,'z111/engine/r12_launch.py','python')):raise ValueError('Trainer active or ambiguous.')
        if (root/mra.MANIFEST).read_bytes()!=mra.manifest_bytes(rc.E,root):raise ValueError('Engine integrity check failed.')
        run=Path(cfg['run_dir']);why=rn.rollback_problem(run) or rn.waiting_problem(run)
        if why or rn.read_stop(run) or (run/'owner-pause.json').exists():raise ValueError('Waiting intervention; resolve it first.')
        if len(rows)!=100:raise ValueError('A set requires exactly 100 lessons.')
        name='app-'+entry['id']
        if birth:
            if cfg['lessons']!=0 or cfg.get('curriculum_file') or cfg.get('birth_from') or run.exists():raise ValueError('Birth requires untouched, unreleased zero state.')
            old=[];c2=copy.deepcopy(cfg)
            adaptive=shares.character_shares(shares.fair_share(rows))
            st.update(seed=0,share_mode='owner',stop_share=adaptive['stop_share'],space_share=adaptive['space_share'],watch_keys=[],changes=[],revision='zeddybase-seed0',set_by='Owner: Seed 0 curriculum settings',meaning='Personal Zeddy clean birth; no prior model state inherited.')
            st['changes']=[dict(time=time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime()),operator='Zed',name='birth',seed=0,stop_share=adaptive['stop_share'],space_share=adaptive['space_share'])]
            c2['lineage']=[];c2['growth_groups']=[dict(group=1,start=1,end=100,allowances=cfg['growth_groups'][0]['allowances'])]
            c2['birth']='Seed 0, zero inherited weights; release prepared, not launched.'
        else:
            step=expected['save']
            if rn.joint_steps(run)[-1:]!=[step] or step!=cfg['lessons'] or not step or step%100:raise ValueError('Latest complete set changed.')
            j=run/f'joint-{step:05d}.json'
            if sha(j)!=expected['joint_sha']:raise ValueError('Checkpoint changed.')
            import exchange as ex
            timeline=ex.checkpoint_reports(root,cfg)
            if not timeline or timeline[-1]['joint_sha256']!=expected['joint_sha']:raise ValueError('Committed chain changed.')
            report=run.with_name(run.name+'-exam')/f'exam-g1-{step:05d}.json'
            if not report.is_file() or report.is_symlink() or sha(report)!=expected.get('exam_report_sha'):raise ValueError('Exam review changed; review again.')
            from mobile_exam import read,admin
            result=read(root,step)
            if not result['available'] or result['report_sha']!=expected.get('exam_report_sha') or result['passed']!=expected.get('exam_passed'):raise ValueError('Verified exam evidence changed.')
            why=admin(root).evidence_problem(root)
            if why:raise ValueError(why)
            old=json.loads((root/cfg['curriculum_file']).read_bytes())
            if rc.digest(old)!=cfg['curriculum_sha256']:raise ValueError('Plan digest mismatch.')
            c2=copy.deepcopy(cfg);c2.setdefault('lineage',[]).append(dict(sha256=cfg['curriculum_sha256'],plan=cfg['curriculum_file'],lessons_kept=len(old),pack=name))
            c2['growth_groups'].append(dict(group=max(g['group'] for g in c2['growth_groups'])+1,start=len(old)+1,end=len(old)+100,allowances=cfg['growth_groups'][0]['allowances']))
        new=old+rows;rel=rc.new_plan_path(f'plan-{len(new):05d}-{name}.json')
        sets,unused=cp.schedule(len(new),cfg['sets'],[entry['exam_file']])
        if unused:raise ValueError('Exam scheduling mismatch.')
        c2.update(lessons=len(new),stop_at=len(new),curriculum_file=rel,curriculum_sha256='',sets=sets,curriculum_note='App-reviewed set '+name)
        files,report,new_only=rc.build(c2,new,rel,rc.plan_bytes(new))
        if birth:
            sp.validate(st);shares.check(st,new);files[rc.SETTINGS_FILE]=rc.run_bytes(st)
            files[mra.MANIFEST]=mra.manifest_bytes(rc.E,root,overrides=files)
        if rc.SETTINGS_FILE in files:st=json.loads(files[rc.SETTINGS_FILE])
        rc.publish(files,new_only)
        return dict(plan=rel,lessons=len(new),seed=st['seed'],stop_share=st['stop_share'],space_share=st['space_share'],launched=False)
