from byte_tracking import score,summarize,STOP_METRIC_VERSION
from behavior_audit import audit
from reward_v2 import Observation,classify,RewardV2
from shared_pathways import map_shared
from completion_candidate import observe
from engine_candidate import CompletionBranch
from sleep_transaction import debt_failures
import numpy as np
from types import SimpleNamespace
a=b'Pow!'
cases=[(Observation(a,True),'complete'),(Observation(b'Po',True),'premature_eos'),(Observation(b'X',True),'premature_eos'),(Observation(b'',True),'premature_eos'),(Observation(b'Pow?',True),'incorrect'),(Observation(a+b' ',True),'overrun'),(Observation(a,False,True),'runaway'),(Observation(b'Po',False),'partial')]
for o,want in cases:
 assert classify(o,a)==want
 assert score(o,a)['complete']==(want=='complete')
 from engine_candidate import target_weight
 hits=sum(x==y for x,y in zip(a,o.raw))
 expected=100. if want=='complete' else 100.*hits/(len(a)+target_weight(256))
 event=RewardV2().observe('s',1,o,a,1)
 assert abs(event['positive']-expected)<1e-10
 if want!='complete':assert event['debt']>0
s=score(Observation(b'PXw!',True),a);assert s['prefix']==1 and s['positions']==[True,False,True,True]
items={1:(b'1',a,None),2:(b'2',a,None),3:(b'3',a,None)}
obs={1:Observation(b'Po',True),2:Observation(a,True),3:Observation(b'PXw!',True)}
v=audit(items,obs,track_bytes=True); assert v['complete']==1/3 and v['premature_eos']==1/3
assert v['byte_tracking']['ordered_prefix_bytes']==7 and v['byte_tracking']['positional_bytes_correct']==9
assert v['byte_tracking']['position_accuracy']['middle']==[4,6]
assert v['byte_tracking']['position_accuracy']['punctuation']==[2,3]
assert v['byte_tracking']['position_accuracy']['uppercase']==[3,3]
# Shared stop: AB and CB use the same B->STOP edge. A repeated AB prompt does not inflate distinct target count.
m=CompletionBranch()
for key in ('d:49:65','d:50:67','d:51:65','d:65:66','d:67:66','d:66:256'):m.params[key]=np.array([2.])
items={1:(b'1',b'AB',None),2:(b'2',b'CB',None),3:(b'3',b'AB',None)}
original={k:v.copy() for k,v in m.params.items()}
r=map_shared(m,items);assert r['tested_edges']==6 and r['shared_exact_weights']==1
assert r['weights']['d:66:256']['exact_distinct_answers']==2 and r['weights']['d:66:256']['prefix_distinct_answers']==0
assert r['weights']['d:65:66']['exact_distinct_answers']==1
assert set(m.params)==set(original) and all(np.array_equal(v,original[k]) for k,v in m.params.items())
# A genuinely common prefix edge supports two different words even when neither completes.
m2=CompletionBranch();m2.params={'d:49:65':np.array([2.]),'d:50:65':np.array([2.]),'d:65:66':np.array([2.]),'d:66:256':np.array([2.])}
r=map_shared(m2,{1:(b'1',b'ABX',None),2:(b'2',b'ABY',None)})
assert r['shared_exact_weights']==0 and r['shared_prefix_weights']==1
assert r['weights']['d:65:66']['prefix_distinct_answers']==2
# Debt recovery must recognize truncated nonempty output as the same diagnosis.
c=SimpleNamespace(model=m2,reward=RewardV2())
c.reward.observe('s',1,Observation(b'AB',True),b'ABX',1)
assert debt_failures(c,{1:(b'1',b'ABX',None)},'premature_eos')==[1]
assert STOP_METRIC_VERSION==2
print('PASS exact scoring, early stop, mismatched short stop, independent byte positions, prefix, punctuation, case, shared STOP, shared prefix, distinct targets, no mutation, debt diagnosis')
