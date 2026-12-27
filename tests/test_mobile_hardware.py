"""Hardware-only fixtures. No training, no actual device thresholds applied."""
from pathlib import Path
import sys,tempfile,json,shutil
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb,mobile_hardware as hw,mobile_worker as worker
with tempfile.TemporaryDirectory(prefix='zb-hardware-fixture-') as d:
    base=Path(d)
    for f in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/f,base/f)
    def req(a,**k):return json.loads(pb.request(str(base),a,json.dumps(k)))
    def ok(a,**k):
        r=req(a,**k);assert r['ok'],(a,r);return r['data']
    default=ok('hardware-get');cfg=default['settings'];assert not any(v for k,v in cfg.items() if isinstance(v,bool))
    assert hw.check(cfg,dict(thermal_level=6,battery_pct=0,battery_c=99,ram_mib=0,storage_mib=0)) is None
    sample=dict(thermal_level=0,battery_pct=100,battery_c=25,ram_mib=4096,storage_mib=16384)
    for enabled,key,limit,compare,reason in hw.SENSORS:
        c=dict(cfg,**{enabled:True});assert hw.check(c,sample) is None
        assert hw.check(c,{})[0]=='unavailable'
        bad=dict(sample,**{key:(c[limit] if compare(c[limit],c[limit]) else c[limit]-1)})
        assert hw.check(c,bad)[0]=='limit'
    assert not req('hardware-set',settings=dict(cfg,battery_min_pct=True),revision=default['revision'],confirm=True)['ok']
    assert not req('hardware-set',settings=dict(cfg,auto_resume=True),revision=default['revision'],confirm=True)['ok']
    assert not req('hardware-set',settings=cfg,revision='bad',confirm=True)['ok']
    assert not req('hardware-set',settings=cfg,revision=default['revision'],confirm=False)['ok']
    chosen=ok('hardware-set',settings=dict(cfg,battery_enabled=True),revision=default['revision'],confirm=True)
    assert chosen['settings']['battery_enabled']
    assert not req('hardware-set',settings=cfg,revision=default['revision'],confirm=True)['ok']
    class Probe:
        def __init__(self,vals):self.vals=list(vals);self.last={}
        def snapshot(self):
            if self.vals:self.last=self.vals.pop(0)
            return json.dumps(self.last)
    assert not worker.AndroidGuard(base,'fixture',probe=Probe([dict(sample,battery_pct=1)])).enforce_affinity()[2]
    assert 'Battery' in hw.status(base)['reason']
    # Cooldown simulation, no real wait or training. Replace time globals only during this fixture.
    cur=ok('hardware-get');chosen=ok('hardware-set',settings=dict(cfg,battery_enabled=True,auto_resume=True,cooldown_seconds=10,max_wait_minutes=1),revision=cur['revision'],confirm=True)
    import time
    tm=[0];oldmono=time.monotonic;oldsleep=time.sleep
    class Gate:
        def gate(self,x):assert x=='launch'
    try:
        time.monotonic=lambda:tm[0]
        time.sleep=lambda seconds:tm.__setitem__(0,tm[0]+seconds)
        guard=worker.AndroidGuard(base,'fixture',probe=Probe([sample,dict(sample,battery_pct=1),sample]),engine=Gate())
        assert guard.enforce_affinity()[2]
        assert guard.enforce_affinity()[2] and tm[0]>=10 and not guard.stop_req
        guard=worker.AndroidGuard(base,'fixture',probe=Probe([sample,dict(sample,battery_pct=1)]),engine=Gate())
        assert guard.enforce_affinity()[2]
        assert not guard.enforce_affinity()[2] and 'expired' in guard.reason
        # Startup limits refuse rather than creating automated starts.
        guard=worker.AndroidGuard(base,'fixture',probe=Probe([dict(sample,battery_pct=1)]),engine=Gate())
        before=tm[0];assert not guard.enforce_affinity()[2] and tm[0]==before
        guard=worker.AndroidGuard(base,'fixture',probe=Probe([sample,dict(sample,battery_pct=1)]),engine=Gate());assert guard.enforce_affinity()[2]
        (base/'android-immediate-stop.json').write_text(json.dumps(dict(nonce='fixture')))
        assert not guard.enforce_affinity()[2] and 'Owner' in guard.reason
        (base/'android-immediate-stop.json').unlink()
    finally:time.monotonic=oldmono;time.sleep=oldsleep
    cur=ok('hardware-get');ok('hardware-set',settings=cfg,revision=cur['revision'],confirm=True)
    # CPU default leaves existing affinity exactly unchanged.
    import os
    original=os.sched_getaffinity(0);g=worker.AndroidGuard(base,'fixture',probe=Probe([{}]))
    assert g.enforce_affinity()[2] and os.sched_getaffinity(0)==original;g.release()
    # Pending launch refuses settings; no worker was started.
    (base/'android-launch.json').write_text('{}')
    assert not req('hardware-set',settings=cfg,revision=hw.revision(cfg),confirm=True)['ok']
    (base/'android-launch.json').unlink()
    backup=ok('backup-create')
    import zipfile
    with zipfile.ZipFile(base/'backup-export.zip') as z:assert not any('hardware-' in n for n in z.namelist())
    assert ok('status')['unborn'] and not (base/'workspace/runs/zeddybase').exists()
print('PASS: defaults off, all sensor limits, unavailable readings, stale/invalid settings, simulated cooldown recovery/timeout/owner stop, no startup auto-launch, unchanged affinity, device-local backup exclusion; no training')
