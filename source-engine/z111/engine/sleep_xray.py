"""Opt-in, append-only Sleep telemetry. Never feeds training decisions."""
import os,json,time
from contextvars import ContextVar
from contextlib import contextmanager
from pathlib import Path
_scope=ContextVar('sleep_xray_scope',default=None)
@contextmanager
def scope(step):
    token=_scope.set(step)
    try:yield
    finally:_scope.reset(token)
def emit(kind,**data):
    path=os.environ.get('MYZEDDY_SLEEP_XRAY');step=_scope.get()
    if not path or step is None:return
    try:
        row=dict(time=time.time(),pid=os.getpid(),step=step,event=kind,**data)
        with open(path,'a',encoding='utf-8') as f:f.write(json.dumps(row,default=str,allow_nan=False)+'\n');f.flush()
    except Exception:pass
def active():return bool(os.environ.get('MYZEDDY_SLEEP_XRAY')) and _scope.get() is not None
if __name__=='__main__':
    import sys
    p=Path(sys.argv[1]);print('Sleep X-ray — trial events are NOT committed weights',flush=True)
    while not p.exists():time.sleep(.5)
    with p.open() as f:
        while True:
            line=f.readline()
            if line:
                try:
                    r=json.loads(line);print(json.dumps(r,ensure_ascii=False),flush=True)
                except ValueError:pass
            else:time.sleep(.25)
