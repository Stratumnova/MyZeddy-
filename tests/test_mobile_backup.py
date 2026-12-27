"""Portable backup, restore and compatible migration without any lesson or optimizer update."""
import sys,json,shutil,tempfile,zipfile,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb,mobile_backup as mb,mobile_control as mc
with tempfile.TemporaryDirectory(prefix='zb-backup-fixture-') as d:
    p=Path(d);w=p/'workspace'
    for f in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/f,p/f)
    def req(action,**a):return json.loads(pb.request(str(p),action,json.dumps(a)))
    def ok(action,**a):
        r=req(action,**a);assert r['ok'],(action,r);return r['data']
    mc.FINAL_LAUNCH_APPROVED=True
    ok('owner-authorize',confirm=True);ok('draft-first',replace=True)
    v=ok('queue-preview');ok('queue-add',approved_sha256=v['sha256'])
    v=ok('release-preview');ok('release-execute',approval=v['approval'])
    import trainer_candidate as tc
    t=tc.Trainer();rows=t.bind_curriculum();rd=w/'runs/zeddybase';rd.mkdir()
    parent=t.save(rd)
    t.meta.update(step=25,absolute_lesson_step=25,mailbox_report=dict(step=25));t.opt.step=25
    t.items={i+1:(r[1].encode(),r[2].encode(),None) for i,r in enumerate(rows[:25])}
    t.save(rd,parent)
    before={x.name:mb.sha(x) for x in rd.glob('*') if x.name.startswith(('neural-','joint-','governance-'))}
    out=ok('backup-create');assert out['files']>100
    shutil.copyfile(p/'backup-export.zip',p/'backup-import.zip')
    review=ok('backup-preview');assert review['save']==25
    assert not req('backup-restore',approval='bad',confirm=True)['ok']
    assert not req('backup-restore',approval=review['approval'])['ok']
    # Preserve prior state; authorization is not restored.
    res=ok('backup-restore',approval=review['approval'],confirm=True)
    assert (p/'state-archives'/res['archive']/'old-workspace').is_dir()
    assert ok('status')['saved']==25 and not ok('status')['training_enabled']
    assert before=={x.name:mb.sha(x) for x in rd.glob('*') if x.name.startswith(('neural-','joint-','governance-'))}
    assert not (p/'companion/live-authorization.json').exists()
    # Tampered payload and unsafe paths refuse without touching current state.
    with zipfile.ZipFile(p/'backup-import.zip','a') as z:z.writestr('../escape','no')
    assert not req('backup-preview')['ok']
    assert not (p.parent/'escape').exists()
    # Compatible repackage: identical members, different ZIP container bytes.
    with zipfile.ZipFile(p/'runtime.zip') as z, zipfile.ZipFile(p/'runtime-next.zip','w') as new:
        for n in z.namelist():new.writestr(n,z.read(n))
    (p/'runtime-next.sha256').write_text(mb.sha(p/'runtime-next.zip')+'\n')
    res=mb.migrate(p);assert res['restored']
    assert ok('status')['saved']==25 and not ok('status')['training_enabled']
    assert before=={x.name:mb.sha(x) for x in rd.glob('*') if x.name.startswith(('neural-','joint-','governance-'))}
    # Simulate interruption after old workspace has been archived but before new installed.
    stage=mb.new_archive(p);shutil.copytree(w,stage/'new-workspace')
    j=dict(schema='zeddybase-state-swap-v1',id=stage.name,slots={'workspace':dict(old=mb.fingerprint(w),new=mb.fingerprint(stage/'new-workspace'))})
    mb.write(p/mb.JOURNAL,mb.canonical(j));w.rename(stage/'old-workspace')
    assert mb.recover(p)['restored'] and mb.fingerprint(w)==j['slots']['workspace']['new']
    assert not (p/mc.TICKET).exists()
    mc.FINAL_LAUNCH_APPROVED=False
print('PASS: backup digest, authorized restore, archived previous state, corrupt archive refusal, compatible migration, interrupted state recovery; no training')
