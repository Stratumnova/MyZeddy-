"""Personal Zeddybase. Each pass compares against its untouched baseline."""
from collections import Counter
from completion_candidate import observe
from pathlib import Path
import json,math
cfg=json.loads(Path(__file__).with_name("z111-settings.json").read_text())
L=cfg['sleep_answers_lost_max']
G=cfg['sleep_answers_gained_min']

def pairs(seqs):
    return {i:(bytes(s[:p]),bytes(s[p:-1])) for i,(s,p) in seqs.items()}

def profile(m,keys):
    wrong=Counter()
    premature=runaway=0
    for q,a in set(keys.values()):
        o=observe(m,q)
        if not (o.raw==a and o.terminated):
            wrong[o.raw[:1]]+=1
            premature+=int(o.terminated and len(o.raw)<len(a))
            runaway+=int(o.budget_exhausted)
    return dict(peak=max(wrong.values(),default=0),premature=premature,runaway=runaway)

def last_gain(meta,keys,wake):
    reports=meta.get('sleep_reports') or []
    if not reports:return 0
    last=reports[-1];decision=last.get('decision',{})
    if last.get('step')!=wake-100 or not last.get('accepted') or not decision.get('committed'):return 0
    def changed(name):return {keys[i] for i in decision[name]}
    try:return max(0,len(changed('gained_lessons'))-len(changed('lost_lessons')))
    except KeyError:return 0

def limit(count):
    return count*L//100

def trade(keys,before,after,count,allowance,old=None,new=None):
    a={keys[i] for i in before};b={keys[i] for i in after}
    lost=len(a-b);gain=len(b-a)
    required=(lost*G+L-1)//L
    latch=bool(old and new and 0<lost<=allowance and old['peak']>=2 and new['peak']<old['peak']
        and new['premature']<=old['premature'] and new['runaway']<=old['runaway'])
    reason=('retained' if not lost else 'exchange' if lost<=limit(count) and gain>=required
            else 'latch' if latch else 'rejected')
    return dict(ok=reason!='rejected',reason=reason,before=len(a),lost=lost,gained=gain,
                weight_count=count,loss_limit=limit(count),required_gains=required,last_sleep_gain=allowance,
                distinct_targets=len({x[1] for x in b}),old=old,new=new)

def choose(a,b,keys,count,best):
    n=a['level'];margin=a['context_margin'];loss=a['loss']
    cap=count*cfg['sleep_margin_allowance_pct']/100
    drop=max(0.,b[4]-margin)
    net=len({keys[i] for i in a['context_gained_ids']})-len({keys[i] for i in a['context_lost_ids']})
    cost=drop/max(1,net)
    tr=a['trade'];a.update(distinct_net=net,margin_cap=cap,margin_drop=drop,cost=cost)
    checks=dict(answers=tr['ok'],margin=drop<=cap+1e-10,
        context=a['context']>=b[3]*(1-cfg['sleep_context_allowance_pct']/100)-1e-9,
        loss=loss<=b[1]*(1+cfg['sleep_loss_allowance_pct']/100)+1e-10,
        improves=loss<b[1]-1e-12 or margin>b[4]+1e-12,
        finite=all(map(math.isfinite,(loss,b[1],b[4],margin,a['context']))))
    # No lower pass must qualify. A larger pass needs additional value.
    wider=best is None or net>best['distinct_net']
    lower=best is None or loss<best['loss']-1e-12
    cheaper=best is None or cost<=best['cost']
    more=best is None or tr['distinct_targets']>best['trade']['distinct_targets']
    release=tr['reason']=='latch' and (not best or best['trade']['reason']!='latch')
    useful=net>0 or tr['gained']>tr['lost'] or margin>b[4]+1e-12
    rules={1:not a['added'] and net>=0 and loss<b[1],
           2:useful and (wider or (lower and net>=best['distinct_net'])),
           3:useful and lower and (wider or more),
           4:useful and wider and (cheaper or more),
           5:useful and (wider or more) and lower and cheaper}
    checks['level']=rules[n] or release
    a['checks']={k:bool(v) for k,v in checks.items()}
    return all(a['checks'].values())
