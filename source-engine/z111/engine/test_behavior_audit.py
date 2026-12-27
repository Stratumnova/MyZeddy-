from behavior_audit import *
from reward_v2 import Observation
items={1:(b"first a b c",b"a",1),2:(b"last a b c",b"c",1)}
a=audit(items,{1:Observation(b"cccc",False,True),2:Observation(b"cccc",False,True)})
assert a["collapse"]==1 and a["runaway"]==1 and a["joint"]==0
b=audit(items,{1:Observation(b"a",True),2:Observation(b"c",True)})
assert b["collapse"]==0 and b["joint"]==1 and b["complete"]==1
assert adapt_rate(.02,[1]*25+[0]*25)==.025
assert adapt_rate(.02,[0]*25+[1]*25)==.016
assert decay_positive(100,.02,100)<14
assert recover_debt(80,False)==80 and recover_debt(80,True)==55
print("PASS matched-context collapse, joint completion, adaptive decay, debt cannot expire without recovery")
