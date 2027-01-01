"""Training only. A Unicode scalar has one unit even if encoded as several bytes."""
def parts(raw):
    return bytes(raw).decode('utf8','surrogateescape')

def weights(seq,p,stop,space):
    out=[]
    for c in parts(seq[p:-1]):
        n=len(c.encode('utf8','surrogateescape'))
        out.extend([(space if c==' ' else 1.)/n]*n)
    return out+[stop]

def score(obs,target,stop):
    expected=parts(target)
    actual=parts(obs.raw)
    hits=sum(a==b for a,b in zip(expected,actual))
    complete=obs.terminated and obs.raw==target
    return (hits+stop*int(complete))/(len(expected)+stop)
