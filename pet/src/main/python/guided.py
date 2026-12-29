"""Local lesson planner. No model access or training. Uses the normal sealed exam and queue APIs."""
import json,random,secrets,string,time,statistics
from pathlib import Path
TOPICS=['First steps','Letters and numbers','Symbols','Unicode','Emoji','Heavy front load','Shared pathways','Short words','Mixed practice']
ASCII=string.ascii_letters+string.digits
PALETTE=[ASCII,string.punctuation,'éàäèçñöüíøß±×÷Ωαβπθλσφψδημτ','日月星雨空山川水火木森花雪猫犬鳥魚風光音海金石竹','🌊🌞🌈🌙🍎🐈🐶🐟🦋🌱🚀🏠🎨🌍🐝🐢🍀🌼🌻🌵🐤🐳🍌🐰']
WORDS='cat dog red sky sun bee hat pen cup map sea day run sit hop fox box owl ant dew egg ice joy key mud oak paw ray tea van web yam zip is hi on at it go up no me we us in to do so'.split()
def make(topic,seed,blocked):
    rng=random.Random(seed)
    seen=set(blocked)
    def row(n,exam):
        group=topic if topic!=8 else (n%8)
        for _ in range(2000):
            sub='Copy'
            c=rng.choice(PALETTE[{2:1,3:2+n%2,4:4}.get(group,0)])
            lead=rng.choice(['Go','Tap','Write','Echo','say','Show','Give','Read','Copy','Get'])
            if group==5:
                arr=[rng.choice(PALETTE[i]) for i in [0,2,3,4]]
                j=n%4; c=''.join(arr[j:]+arr[:j]);q=c;sub='Mixed UTF-8 sequence'
            elif group==7:
                c=rng.choice(WORDS);q=lead+' '+c;sub='Word'
            elif group==6:
                q=lead+c+(rng.choice(':;|<') if n%2 else '')
                sub='One back' if n%2 else 'At end'
            elif group==0 and not exam and n<50:q=c if _<40 else lead+c
            elif group==2:q=lead+' '+c
            else:q=lead+c
            if q not in seen and (exam or not lesson or lesson[-1][2]!=c):
                seen.add(q);return q,c,sub
        raise ValueError('No fresh prompts left for this topic. Choose another subject.')
    lesson=[];items=[]
    for n in range(100):
        q,c,_=row(n,False);lesson.append(['manual',q,c])
    for n in range(100):
        q,c,sub=row(n,True);items.append(dict(subject=sub,prompt=q,answer=c))
    return lesson,dict(title=TOPICS[topic]+' '+str(seed),items=items)
def handle(base,root,state,action,a):
    import mobile_exam_builder as eb,companion as c,queue_plan as qp,mobile_sequence as seq,mobile_control as mc
    v=c.dispatch('draft',{},root,state)
    if v['rows'] or qp.queue(v) or (state/'exam-draft.json').exists():raise ValueError('Finish or export and clear the existing draft, exam and queue first.')
    s=mc.status(root)
    if s['running'] or s['launch_pending'] or seq.status(base).get('armed') or (s['lessons'] and s['last_save']!=s['lessons']):raise ValueError('Finish the current set and hold the queue first.')
    topic=a['topic'];seed=int(a.get('seed',secrets.randbits(31)))
    if topic not in range(len(TOPICS)) or not 0<=seed<2**31:raise ValueError('Check subject and seed (0 to 2147483647).')
    rows,doc=make(topic,seed,eb.blocked(root,v))
    v.update(rows=rows,title=doc['title'])
    eb.check(doc,root,v)
    preview=qp.check(v,root,True)
    token=eb.sha(eb.canon([preview['sha256'],doc]))
    if action=='guided-preview':return dict(rows=rows,seed=seed,approval=token)
    if a.get('approval')!=token or a.get('confirm') is not True:raise ValueError('Plan changed. Review again.')
    qp.apply('queue-add',dict(approved_sha256=preview['sha256']),v,root,c.preview)
    def op(name,**kw):return eb.handle(base,root,state,name,kw)
    op('exam-save-draft',doc=doc,approval=eb.sha(eb.canon(doc)))
    t=op('exam-seal-preview')
    result=op('exam-seal',approval=t['approval'],confirm=True)
    v['queue'][0].update(exam_file=result['file'],exam=doc['title'])
    qp.check(v,root)
    c.atomic(state/'draft.json',v)
    return dict(queued=True)
def estimate(run,step,end,running):
    if not running or step is None or step>=end:return ''
    run=Path(run)
    def stamp(n):return (run/('joint-%05d.json'%n)).stat().st_mtime
    try:
        times={i:stamp(i)-stamp(i-25) for i in range(max(25,step-275),step+1,25)}
        # Exclude first packets after boundaries, which include time the user was away.
        awake=[v for i,v in times.items() if i%100 in (50,75) and v>0]
        sleeps=[v for i,v in times.items() if i%100==0 and v>0]
        if not awake:return 'Estimating after two saves'
        unit=statistics.median(awake[-4:])
        last=statistics.median(sleeps[-2:]) if sleeps else unit*3
        total=sum(last if n%100==0 else unit for n in range(step+25,end+1,25))
        start=run/'trainer-started.json'
        total-=max(0,time.time()-max(stamp(step),start.stat().st_mtime))
        if total<60:return 'Timing varies · updating'
        fmt=lambda t:('%d min'%max(1,round(t/60)) if t<3600 else '%.1f h'%(t/3600))
        return 'Est. '+fmt(total*.65)+' – '+fmt(total*1.6)
    except OSError:return 'Estimating'
