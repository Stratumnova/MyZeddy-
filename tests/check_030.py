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
    before=set(old.namelist())
    assert len(new.namelist())==len(set(new.namelist()))
    assert before<=set(new.namelist())
    assert set(new.namelist())-before=={'z111/engine/character_credit.py','z111/engine/sleep_policy.py'}
    changed={k for k in new.namelist() if k not in before or old.getinfo(k).CRC!=new.getinfo(k).CRC}
    assert len(changed)==20,len(changed)
    for name in changed:
        assert name.startswith(('bridge/','z111/engine/'))
        assert new.read(name)==Path('source-apps' if name.startswith('bridge/') else 'source-engine',name).read_bytes()
    st=json.loads(new.read('z111/engine/z111-settings.json'))
    policy=json.loads(new.read('z111/engine/settings-policy.json'))
    assert all(st[k]==v for k,v in policy['policy_fixed'].items())
    assert st['sleep_margin_allowance_pct']==25
import share_policy as shares
for a,v in [('A',.1),('🔴',.1)]:
    assert shares.character_shares(shares.fair_share([[1,'copy',a]]))==dict(stop_share=v,space_share=1.)
assert shares.character_shares(shares.fair_share([[i,'copy',chr(1000+i)] for i in range(100)]))['stop_share']==.02
print('PASS limits, STOP, UTF-8, 200 batches, pathways, shared runtime, adaptive settings')
import character_credit as credit,sleep_policy as sleep
assert credit.weights(list('A🥚 '.encode())+[256],0,.04,1.)==[1,.25,.25,.25,.25,1,.04]
assert 0<credit.score(ask('ax',1,False),b'a',.1)<1
assert credit.score(ask('a',1),b'a',.1)==1
keys={i:(str(i).encode(),bytes([i])) for i in range(100)}
assert sleep.trade(keys,range(30),range(30,70),100,0)['ok']
assert not sleep.trade(keys,range(30),range(30,69),100,0)['ok']
assert not sleep.trade(keys,range(31),range(31,80),100,0)['ok']
before=dict(peak=10,premature=1,runaway=1)
after=dict(before,peak=9)
assert sleep.trade(keys,[1,2],[2],100,1,before,after)['reason']=='latch'
assert not sleep.trade(keys,[1,2],[2],100,1,before,dict(after,runaway=2))['ok']
print('PASS character credit, answer exchanges, latch guard')
