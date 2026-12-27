"""Compare normal and recurrent-ablated behavior without changing source."""
import copy,math
from completion_candidate import observe
def compare(model,pairs):
    ablated=copy.deepcopy(model)
    for k in list(ablated.params):
        if k.startswith("r:"):del ablated.params[k]
    def measure(m):
        rows=[]
        for a,b in pairs:
            states=[]
            for q in (a,b):
                h={};z={}
                for x in q:h,z=m.tick(x,h,m.edges())
                states.append((h,z))
            def distance(x,y):return math.sqrt(sum((x.get(k,0)-y.get(k,0))**2 for k in set(x)|set(y)))
            rows.append(dict(hidden=distance(states[0][0],states[1][0]),logits=distance(states[0][1],states[1][1]),same_output=observe(m,a)==observe(m,b)))
        return rows
    return dict(normal=measure(model),ablated=measure(ablated))
