"""Read-only synthetic checks. No learner, exam files or training required."""
from pathlib import Path
import sys,hashlib,zipfile,json
sys.path[:0]=['pet/src/main/python','source-engine/z111/engine']
import answer_limits as limits,guided,mobile_xray as xr,completion_candidate as cc,byte_tracking
class Fake:
    def __init__(self,sequence):self.seq=iter(sequence)
    def tick(self,*args):return {},{next(self.seq):1}
    def edges(self):return {}
def ask(text,cap,stop=True):
    cc.RUNAWAY_CAP=cap
    return cc.observe(Fake([*text.encode()]+([256] if stop else [])),b'x')
v=limits.DEFAULT.copy()
assert limits.effective(v,10)==14 and limits.effective(v,500)==128
assert limits.effective(dict(v,mode='manual'),10)==16
assert limits.effective(dict(v,mode='fixed'),10)==8
for key,value in [('manual',0),('minimum',129),('maximum',513),('extra',-1),('fixed',True)]:
    try:limits.validate(dict(v,**{key:value}))
    except ValueError:continue
    raise AssertionError(key)
for s in ['seven nine','🥚'*20,'a b','é','猫'*8]:
    obs=ask(s,len(s));assert obs.terminated and obs.raw==s.encode()
    obs=ask(s+'x',len(s));assert not obs.terminated and obs.raw==s.encode() and obs.budget_exhausted
    assert not byte_tracking.score(obs,s.encode())['complete']
    assert cc.cutoff_reason(obs)=='character_limit'
assert ask('seven nine',8).raw==b'seven ni'
assert ask('seven nine',14).terminated
assert cc.cutoff_reason(cc.observe(Fake([128]*58),b'x'))=='action_budget'
for topic in ('digits','letters','math','mix'):
    for seed in range(50):
        blocked={'one','3 + 2 =','Copy x'}
        rows=guided.basics(100,seed,blocked,topic)
        assert len(set(r[1] for r in rows)-blocked)==100
        for _,q,a in rows:
            assert len(a)==1
            if '+' in q or '-' in q:
                x,op,y=q.rstrip(' =?').split()
                assert int(a)==(int(x)+int(y) if op=='+' else int(x)-int(y))
        assert rows==guided.basics(100,seed,blocked,topic)
out=xr.connectivity({'i:65:3':1,'o:3:65':1,'d:65:256':1,'r:3:4':1},{'presented':[[1,'41','c3a9',None]]},50,{})
lines=' '.join(out['entries'])
for s in ['A   U+0041','IN 2   OUT 1','To H3','From H3','H3 → H4','195 · 0xC3','169 · 0xA9','STOP']:assert s in lines,s
a=Path('pet/build/answer-assets/runtime.zip')
assert hashlib.sha256(a.read_bytes()).hexdigest() in Path('pet/src/main/python/mobile_backup.py').read_text()
with zipfile.ZipFile('tools/runtime-base/runtime.zip') as old,zipfile.ZipFile(a) as new:
    assert old.namelist()==new.namelist()
    assert {k for k in old.namelist() if old.getinfo(k).CRC!=new.getinfo(k).CRC}=={'z111/engine/byte_tracking.py','z111/engine/completion_candidate.py'}
    for name in ('completion_candidate.py','byte_tracking.py'):
        assert new.read('z111/engine/'+name)==Path('source-engine/z111/engine',name).read_bytes()
print('PASS: limits, STOP, UTF-8, 200 generated batches, pathways, two-file payload delta')
