"""Retention-gated consolidation and pruning."""
import collections,math,copy,json
from pathlib import Path
import numpy as np
from regulated_growth_candidate import GrowthAudit
SETTINGS=json.loads(Path(__file__).with_name("z111-settings.json").read_text())  # Zeddybase F04: birth_protection_sleeps (checked as exactly 2 by settings_policy)
def consolidate(m,opt,frozen,report=None):
 """Zeddybase C02: the full merge group is formed first; a group is skipped whole if ANY participant (survivor or a unit that
 would be removed, through any of its in or out weights) is frozen or newborn-protected. report (a list) gets every committed
 merge and every skipped group; it is only written to, never read."""
 groups=collections.defaultdict(list);ins=collections.defaultdict(list);outs=collections.defaultdict(list);linked=set()
 for k,v in m.params.items():
  t,a,b=k.split(':');a=int(a);b=int(b)
  if t=='i':ins[b].append((a,k))
  if t=='o':outs[a].append((b,k))
  if t=='r':linked.update((a,b))
 for j,ii in ins.items():
  if j not in linked and len(ii)==1 and outs[j]:groups[(ii[0][0],tuple(sorted(a for a,k in outs[j])))].append(j)
 def matrix():
  e=m.edges();return np.array([[z.get(i,0.) for i in range(257)] for b in range(256) for _,z in [m.tick(b,{},e)]])
 before=matrix();old={k:v.copy() for k,v in m.params.items()};removed=[];changed=[]
 for js in groups.values():
  if len(js)<2:continue
  if any(k in frozen for l in js for _,k in ins[l]+outs[l]):
   if report is not None:report.append(dict(kind='merge_skipped_protected',units=sorted(js)))
   continue
  j=max(js,key=lambda j:abs(float(m.params[ins[j][0][1]][0])))
  a=math.tanh(float(m.params[ins[j][0][1]][0]))
  if not a:continue
  gone=[]
  for b,k in outs[j]:
   m.params[k][0]=sum(math.tanh(float(m.params[ins[l][0][1]][0]))*float(m.params[dict(outs[l])[b]][0]) for l in js)/a;changed.append(k)
  for l in js:
   if l!=j:
    for _,k in ins[l]+outs[l]:removed.append(k);gone.append(k);del m.params[k]
  if report is not None:report.append(dict(kind='merge',survivor=j,units=sorted(js),removed=gone,rewired=[k for _,k in outs[j]]))
 after=matrix();delta=float(np.max(abs(after-before)))
 if delta>1e-12 or np.any(after.argmax(1)!=before.argmax(1)):
  m.params.clear();m.params.update(old);raise RuntimeError('consolidation parity failed')
 for k in removed:opt.m.pop(k,None);opt.v.pop(k,None)
 for k in changed:opt.m[k]=np.zeros(1);opt.v[k]=np.zeros(1)
 print('CONSOLIDATE',opt.step,len(removed),len(m.params),delta,flush=True)
 return len(removed)
def birth_protected(meta):
    """Birth protection (Zed 2026-12-24): a weight born in this run is protected until two accepted Sleeps have completed
    after its birth (a Sleep it was born in does not count; rolled-back Sleeps never count). Weights carried in from a save
    (a rollback point or an earlier run's checkpoint) have no birth record here and are not new: no birth protection."""
    n=meta.get('sleep_cycles',0);keep=SETTINGS["birth_protection_sleeps"]  # Zeddybase F04: the setting (2), not a literal
    return {k for k,s in meta.get('birth_sleeps',{}).items() if n-s<keep}
def maintain(m,o,seqs,step,births,last,frozen=(),protected=frozenset()):
    audit=GrowthAudit().audit
    def measure():
        return (sum(m.loss_and_grad(*s)[0] for s in seqs)/len(seqs),{i for i,s in enumerate(seqs) if audit(m,*s)[0]},sum(audit(m,*s)[1] for s in seqs[-25:]))
    base=measure();tm,to=copy.deepcopy((m,o))
    log=[]  # Zeddybase C01 audit: what this maintenance merged, removed and tried (written only, never read)
    merged=consolidate(tm,to,set(frozen)|set(protected),log)
    def valid(a,b):return a[0]<=b[0]+1e-10 and b[1]<=a[1] and a[2]>=b[2]-1e-10
    # Measure actual consolidated model using isolated state.
    def trial_measure():
        return (sum(tm.loss_and_grad(*s)[0] for s in seqs)/len(seqs),{i for i,s in enumerate(seqs) if audit(tm,*s)[0]},sum(audit(tm,*s)[1] for s in seqs[-25:]))
    if not valid(trial_measure(),base):return dict(merged=0,pruned=0,committed=False,reason='consolidated trial would lose loss, right answers or context: nothing committed',proposed=log)
    pruned=0;removed=[];kept=[]
    for k in sorted(tm.params,key=lambda k:abs(tm.params[k][0])):
        if pruned>=2:break
        if k in frozen or abs(tm.params[k][0])>=.01 or k in protected or step-last.get(k,step)<50:continue
        before=trial_measure();v=tm.params.pop(k)
        if valid(trial_measure(),before):to.m.pop(k);to.v.pop(k);pruned+=1;removed.append(dict(key=k,value=float(v[0]),reason='|w|<0.01, unchanged 50+ lessons, not frozen or newborn, loss/right answers/context not worse'))
        else:tm.params[k]=v;kept.append(k)
    m.params.clear();m.params.update(tm.params);o.m=to.m;o.v=to.v
    return dict(merged=merged,pruned=pruned,committed=True,merges=[x for x in log if x['kind']=='merge'],skipped_groups=[x for x in log if x['kind']!='merge'],removed=removed,tried_kept=kept)
