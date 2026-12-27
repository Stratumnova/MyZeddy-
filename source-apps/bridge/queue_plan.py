"""Sequential set planner, not a live scheduler. Queue state is app-owned drafts only."""
import hashlib,json,time,uuid
from pathlib import Path
import curriculum_policy as cp
import exchange as ex

def digest(rows):
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def anchor(root):
    cfg=ex.load(root/'z111/engine/r12-run.json')
    return dict(run=cfg['run_id'],base=cfg['lessons'],plan_sha256=cfg.get('curriculum_sha256',''))
def queue(v):
    q=v.setdefault('queue',[])
    if not isinstance(q,list) or len(q)>4:raise ValueError('Invalid four-set queue.')
    ids=set()
    for e in q:
        if not isinstance(e,dict) or not isinstance(e.get('id'),str) or e['id'] in ids or not isinstance(e.get('rows'),list) or len(e['rows'])!=100 or e.get('sha256')!=digest(e['rows']):raise ValueError('Queue integrity failed. No changes made.')
        ids.add(e['id'])
    return q
def rows(v):
    return [r for e in queue(v) for r in e['rows']]
def info(v,root):
    q=queue(v);a=anchor(root)
    return dict(count=len(q),base=a['base'],through=a['base']+100*len(q),held=v.get('queue_held',True),
        mode=v.get('queue_mode','review'),stale=bool(q and v.get('queue_anchor')!=a),
        execution_enabled=False,sets=[dict(id=e['id'],title=e['title'],sha256=e['sha256'],start=a['base']+100*i+1,end=a['base']+100*(i+1),exam=e.get('exam')) for i,e in enumerate(q)])
def check(v,root,add=False):
    a=anchor(root);q=queue(v)
    if a['base']%100:raise ValueError('Finish the released partial set before planning sequential sets.')
    if q and v.get('queue_anchor')!=a:raise ValueError('The released plan changed. Review and rebuild the queue before any scheduling.')
    r=rows(v)
    if add:
        if len(q)>=4:raise ValueError('The queue holds at most four complete 100-lesson sets.')
        if len(v['rows'])!=100:raise ValueError('A queued set must contain exactly 100 lessons in four packets.')
        r+=v['rows']
    if r:
        report=cp.validate(ex.history(root)+r,root)
        return dict(exams_checked=report['exams_catalogued'],count=len(r),sha256=digest([a,r]),anchor=a)
    raise ValueError('No lessons queued.')
def pos(q,entry):
    for i,e in enumerate(q):
        if e['id']==entry:return i
    raise ValueError('Choose an existing queued set.')
def apply(action,args,v,root,first_preview):
    q=queue(v)
    if action=='queue-info':return info(v,root),False
    if action=='queue-preview':
        result=check(v,root,True)
        if not q and not anchor(root)['base'] and anchor(root)['run']=='zeddybase' and v['rows']!=first_preview(root):
            raise ValueError('Official Seed 0 must queue the exact approved Set 1 first.')
        result.update(rows=v['rows'],title=v['title'],queue_count=len(q))
        return result,False
    if action=='queue-add':
        want,_=apply('queue-preview',{},v,root,first_preview)
        if args.get('approved_sha256')!=want['sha256']:raise ValueError('Queue preview changed; validate again.')
        a=anchor(root)
        if not q:v['queue_anchor']=a
        exam='Set 1 sealed exam' if a['base']==0 and not q and v['rows']==first_preview(root) else None
        q.append(dict(id=uuid.uuid4().hex,title=v.get('title') or 'Lesson set',rows=v['rows'],sha256=digest(v['rows']),exam=exam,created_utc=time.strftime('%Y-%m-%d %H:%M UTC',time.gmtime())))
        v.update(rows=[],title='My next set',queue_held=True)
    elif action=='queue-check':
        return dict(**check(v,root),queue=info(v,root)),False
    elif action=='queue-get':
        return q[pos(q,args.get('id'))],False
    elif action=='queue-export':
        e=q[pos(q,args.get('id'))];return dict(filename='Zeddy-Queued-Set.md',markdown=ex.pack_md(e['rows'])),False
    elif action=='queue-remove':
        if args.get('confirm') is not True:raise ValueError('Confirm removing the planned set.')
        i=pos(q,args.get('id'))
        if i==0 and len(q)>1 and anchor(root)['base']==0 and anchor(root)['run']=='zeddybase':raise ValueError('Remove later sets before removing the approved birth set.')
        if args.get('restore') is True:
            if v['rows']:raise ValueError('The current draft is not empty. Export or finish it first.')
            e=q[i];v.update(rows=e['rows'],title=e['title'])
        removed=q.pop(i)
        if args.get('restore') is not True:
            v.setdefault('removed_queue',[]).append(removed)
        v['queue_held']=True
        if not q:v.pop('queue_anchor',None)
    elif action=='queue-move':
        i=pos(q,args.get('id'));direction=args.get('direction')
        if type(direction) is not int or direction not in (-1,1):raise ValueError('Choose up or down.')
        j=i+direction
        if not 0<=j<len(q):raise ValueError('Already at the end of the queue.')
        # The official birth set is pinned at position one.
        if anchor(root)['base']==0 and anchor(root)['run']=='zeddybase' and (i==0 or j==0):raise ValueError('Approved birth Set 1 must remain first.')
        q[i],q[j]=q[j],q[i];v['queue_held']=True
    elif action=='queue-mode':
        mode=args.get('mode')
        if mode not in ('review','sequence') or (mode=='sequence' and args.get('confirm') is not True):raise ValueError('Confirm sequential mode and its risks.')
        v['queue_mode']=mode;v['queue_held']=True
    elif action=='queue-hold':
        if args.get('held') is not True:raise ValueError('Queue execution is not available in this preview.')
        v['queue_held']=True
    else:raise ValueError('Queue action unavailable.')
    return v,True
