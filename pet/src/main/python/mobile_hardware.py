"""Optional device-local limits. Defaults are off; no Android system settings are changed."""
from pathlib import Path
import hashlib,json,math,time
import mobile_backup as mb
DEFAULTS=dict(thermal_enabled=False,thermal_level=3,battery_enabled=False,battery_min_pct=15,
              battery_temp_enabled=False,battery_max_c=42,ram_enabled=False,ram_min_mib=512,
              storage_enabled=False,storage_min_mib=512,cpu_enabled=False,cpu_cores=1,
              auto_resume=False,cooldown_seconds=120,max_wait_minutes=30)
RANGES=dict(thermal_level=(1,3),battery_min_pct=(1,100),battery_max_c=(25,50),
            ram_min_mib=(64,32768),storage_min_mib=(64,262144),cpu_cores=(1,256),
            cooldown_seconds=(10,1800),max_wait_minutes=(1,120))
SENSORS=(('thermal_enabled','thermal_level','thermal_level',lambda x,y:x>=y,'Android thermal status reached selected limit'),
         ('battery_enabled','battery_pct','battery_min_pct',lambda x,y:x<=y,'Battery reached selected minimum'),
         ('battery_temp_enabled','battery_c','battery_max_c',lambda x,y:x>=y,'Battery temperature reached selected limit'),
         ('ram_enabled','ram_mib','ram_min_mib',lambda x,y:x<y,'Available RAM below selected minimum'),
         ('storage_enabled','storage_mib','storage_min_mib',lambda x,y:x<y,'Free private storage below selected minimum'))
def validate(d):
    if type(d) is not dict or set(d)!=set(DEFAULTS):raise ValueError('Unexpected hardware settings.')
    for k,v in DEFAULTS.items():
        x=d[k]
        if type(v) is bool:
            if type(x) is not bool:raise ValueError(k+' must be on or off.')
        else:
            lo,hi=RANGES[k]
            if type(x) is not int or not lo<=x<=hi:raise ValueError(f'{k}: enter an integer {lo}–{hi}.')
    if d['auto_resume'] and not any(d[k] for k,*_ in SENSORS):raise ValueError('Enable a resource guard before enabling cooldown resume.')
    if d['auto_resume'] and d['cooldown_seconds']>=d['max_wait_minutes']*60:raise ValueError('Maximum wait must exceed cooldown time.')
    return dict(d)
def config(base):
    p=Path(base)/'hardware-settings.json'
    return validate(json.loads(p.read_bytes())) if p.is_file() else dict(DEFAULTS)
def revision(d):return hashlib.sha256(mb.canonical(d)).hexdigest()
def status(base):
    p=Path(base)/'hardware-status.json'
    return json.loads(p.read_bytes()) if p.is_file() else dict(state='idle',reason='No hardware guard event recorded.')
def save(base,a):
    import mobile_control as mc
    from mobile_sequence import status as seq_status
    base=Path(base)
    if mc.busy(base) or (base/mc.TICKET).exists() or seq_status(base).get('armed'):
        raise ValueError('Hold the sequence and stop the worker before changing hardware settings.')
    current=config(base)
    if a.get('revision')!=revision(current):raise ValueError('Settings changed; reopen the hardware settings.')
    if a.get('confirm') is not True:raise ValueError('Confirm hardware settings.')
    d=validate(a.get('settings'))
    mb.write(base/'hardware-settings.json',mb.canonical(d))
    return get(base)
def get(base):
    d=config(base)
    return dict(settings=d,revision=revision(d),ranges=RANGES,guard_status=status(base),device_local=True,changed_utc=(time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime((Path(base)/'hardware-settings.json').stat().st_mtime)) if (Path(base)/'hardware-settings.json').exists() else None))
def measure(probe):
    try:
        d=json.loads(str(probe.snapshot())) if probe is not None else {}
        return d if type(d) is dict else {}
    except Exception:return {}
def check(d,sample):
    for enabled,key,limit,compare,reason in SENSORS:
        if not d[enabled]:continue
        v=sample.get(key)
        if type(v) not in (int,float) or not math.isfinite(v):return ('unavailable',key+' reading unavailable; enabled guard refuses training.')
        if compare(v,d[limit]):return ('limit',reason+f' ({v:g}, limit {d[limit]})')
    return None
def event(base,state,reason,sample=None):
    # Avoid writing every lesson. Preserve the last meaningful pause/refusal after manual stop.
    old=status(base);data=dict(state=state,reason=reason,readings=sample or {})
    if old.get('state')!=state or old.get('reason')!=reason:
        data['utc']=time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime())
        mb.write(Path(base)/'hardware-status.json',mb.canonical(data))
    return data
