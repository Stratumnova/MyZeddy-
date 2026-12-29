"""Read-only single-edge ablations. Exact support and emerging ordered-prefix support remain separate."""
from collections import Counter
from completion_candidate import observe
from byte_tracking import score
class EdgeView:
    def __init__(self,model,edges):self.model=model;self._edges=edges
    def edges(self):return self._edges
    def tick(self,*args):return self.model.tick(*args)
def map_shared(model,items,observations=None):
    observations=observations if observations is not None else {k:observe(model,q) for k,(q,a,g) in items.items()}
    baseline={k:score(observations[k],a) for k,(q,a,g) in items.items()}
    hits=[k for k,s in baseline.items() if s['prefix'] or s['complete']]
    edges=model.edges(); rows={}
    for edge in edges if hits else ():
        key=edge[0]; view=EdgeView(model,[e for e in edges if e[0]!=key]);exact=[];prefix=[];lost_positions={}
        for k in hits:
            q,a,_=items[k]; old=baseline[k]; new=score(observe(view,q),a)
            if old['complete'] and not new['complete']:exact.append(k)
            lost=[i for i in range(old['prefix']) if i>=new['prefix']]
            if lost:prefix.append(k);lost_positions[str(k)]=lost
        if exact or prefix:
            distinct=lambda ids:len({items[k][1] for k in ids})
            rows[key]=dict(exact_lessons=exact,exact_distinct_answers=distinct(exact),
                           prefix_lessons=prefix,prefix_distinct_answers=distinct(prefix),prefix_lost_positions=lost_positions)
    shared_exact={k:v for k,v in rows.items() if v['exact_distinct_answers']>=2}
    shared_prefix={k:v for k,v in rows.items() if v['prefix_distinct_answers']>=2}
    return dict(method='single-edge omission; no model mutation; distinct raw targets, not repeated prompts',
                tested_edges=len(edges) if hits else 0,total_edges=len(edges),eligible_lessons=len(hits),
                supporting_weights=len(rows),shared_exact_weights=len(shared_exact),shared_prefix_weights=len(shared_prefix),
                solo_exact_weights=sum(v['exact_distinct_answers']==1 for v in rows.values()),
                solo_prefix_weights=sum(v['prefix_distinct_answers']==1 for v in rows.values()),
                exact_shared_by_family=dict(Counter(k.split(':')[0] for k in shared_exact)),
                prefix_shared_by_family=dict(Counter(k.split(':')[0] for k in shared_prefix)),weights=rows)
