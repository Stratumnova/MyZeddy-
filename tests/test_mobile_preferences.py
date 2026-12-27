"""No training. Validate confirmation, stale state, cosmetic backup, simulated OS clear."""
import sys,json,shutil,tempfile,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb,mobile_preferences as mp,mobile_backup as mb,mobile_control as mc
with tempfile.TemporaryDirectory(prefix='zb-prefs-fixture-') as d:
    top=Path(d);p=top/'app';p.mkdir();external=top/'user-saved.zip';external.write_bytes(b'keep me')
    def bootstrap():
        for f in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/f,p/f)
    bootstrap()
    def req(action,**a):return json.loads(pb.request(str(p),action,json.dumps(a)))
    def ok(action,**a):
        r=req(action,**a);assert r['ok'],(action,r);return r['data']
    v=ok('appearance-get');assert v==mp.DEFAULTS
    assert not req('appearance-set',**dict(v,egg='not emoji'))['ok']
    custom=dict(v,egg='🚀|🍕',home='1️⃣',school='🇺🇸',hatched='🤖')
    assert not req('appearance-set',**dict(v,home='🚀|🍕'))['ok']
    assert ok('appearance-set',**custom)==custom
    assert ok('status')['appearance']==custom
    assert not req('wipe-preview')['ok']
    ok('developer',enabled=True)
    a=ok('wipe-preview');assert not req('wipe-confirm',approval=a['approval'],phrase='bad',confirm=True)['ok']
    assert not req('wipe-confirm',approval=a['approval'],phrase='WIPE MYZEDDY',confirm=True)['ok']
    a=ok('wipe-preview');ok('appearance-set',**dict(custom,egg='🌙'))
    assert not req('wipe-confirm',approval=a['approval'],phrase='WIPE MYZEDDY',confirm=True)['ok']
    # Pending launch is refused without creating or executing any real ticket.
    (p/mc.TICKET).write_text('{}');assert not req('wipe-preview')['ok'];(p/mc.TICKET).unlink()
    ok('appearance-set',**custom);ok('backup-create');shutil.copyfile(p/'backup-export.zip',p/'backup-import.zip')
    assert 'companion/appearance.json' in zipfile.ZipFile(p/'backup-export.zip').namelist()
    ok('appearance-set',**v);r=ok('backup-preview');ok('backup-restore',approval=r['approval'],confirm=True)
    assert ok('appearance-get')==custom
    a=ok('wipe-preview');assert ok('wipe-confirm',approval=a['approval'],phrase='WIPE MYZEDDY',confirm=True)['authorized']
    assert p.joinpath('workspace').exists() # Only Android can perform the real clear.
    pb.reset_modules(p/'workspace');shutil.rmtree(p);p.mkdir();bootstrap()
    assert ok('appearance-get')==v and ok('status')['unborn'] and not ok('status')['released']
    assert external.read_bytes()==b'keep me' and not (p/mc.TICKET).exists()
print('PASS: appearance validation and backup restoration, idle/developer/digest/typed wipe authorization; simulated private reset preserves external file; no training')
