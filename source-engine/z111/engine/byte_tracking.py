"""Autonomous raw byte diagnostics, independent of reward and optimizer."""
from collections import Counter, defaultdict
STOP_METRIC_VERSION=2
PUNCT=set(b'!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~')
def premature_stop(obs, target):
    return obs.terminated and len(obs.raw)<len(target)
def score(obs, target):
    from completion_candidate import cutoff_reason
    got=obs.raw
    positions=[i<len(got) and got[i]==b for i,b in enumerate(target)]
    prefix=0
    for ok in positions:
        if not ok:break
        prefix+=1
    exact_bytes=got==target
    return dict(positions=positions,prefix=prefix,exact_bytes=exact_bytes,
                complete=exact_bytes and obs.terminated,terminated=obs.terminated,
                premature_stop=premature_stop(obs,target),empty_stop=obs.terminated and not got,
                short_matching_prefix=premature_stop(obs,target) and got==target[:len(got)],
                overrun=len(got)>len(target),runaway=obs.budget_exhausted,
                raw_hex=got.hex(),cutoff_reason=cutoff_reason(obs))
def summarize(items, observations):
    count=Counter(); slots=defaultdict(lambda:[0,0]); by_byte=defaultdict(lambda:[0,0])
    for k,(_,target,_) in items.items():
        s=score(observations[k],target)
        count['lessons']+=1
        for key in ('complete','exact_bytes','terminated','premature_stop','empty_stop','short_matching_prefix','overrun','runaway'):
            count[key]+=int(s[key])
        count['ordered_prefix_bytes']+=s['prefix']
        count['answer_bytes']+=len(target)
        count['positional_bytes_correct']+=sum(s['positions'])
        for i,(b,ok) in enumerate(zip(target,s['positions'])):
            roles=['first' if i==0 else 'final' if i==len(target)-1 else 'middle']
            if len(target)==1:roles.append('final')
            if 65<=b<=90:roles+=['uppercase']
            if 97<=b<=122:roles+=['lowercase']
            if b in PUNCT:roles+=['punctuation']
            for role in roles:
                slots[role][0]+=int(ok);slots[role][1]+=1
            role='first' if i==0 else 'final' if i==len(target)-1 else 'middle'
            row=by_byte[(b,role)];row[0]+=int(ok);row[1]+=1
    for role in ('first','middle','final','uppercase','lowercase','punctuation'):slots[role]
    return dict(count,position_accuracy=dict(slots),by_byte={f'0x{b:02x}:{r}':v for (b,r),v in sorted(by_byte.items())})
