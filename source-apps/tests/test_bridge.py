import sys,tempfile,hashlib,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
import companion as c
def refuse(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('expected refusal')
p=c.preview();src=c.load(c.ROOT/'z111/curriculum/sets/set1.json')
assert len(p)==100 and sum(len(a.encode()) for _,q,a in p)==382
for i,((k,q,a),(sk,sq,sa)) in enumerate(zip(p,src)):
    suffix='' if i<50 else '.' if i<90 else ' .'
    assert (k,q,a)==(sk,sq+suffix,sa+suffix)
print('PASS exact Set 1 preview, original order, suffixes, 382 content bytes')
with tempfile.TemporaryDirectory(prefix='zba-fixture-') as d:
    state=Path(d)
    def call(a,**kw):return c.dispatch(a,kw,state_dir=state)
    call('draft-add',kind='manual',question='fixture-new-unrelated',answer='example')
    assert call('draft-check')['count']==1
    refuse(lambda:call('draft-add',kind='manual',question='fixture-new-unrelated',answer='different'))
    refuse(lambda:call('draft-add',kind='1b-solo',question='x',answer='y'))
    assert call('draft-add',kind='1b-solo',question='🍎',answer='🍎')['rows'][-1][0]=='stranger-4b'
    assert call('developer',enabled=True)['developer'] is True
    refuse(lambda:call('developer',enabled='true'))
    assert len(call('draft')['rows'])==2
    refuse(lambda:call('draft-first'))
    assert len(call('draft-first',replace=True)['rows'])==100
    report=call('draft-check');assert report['complete_set'] and report['complete_packets']==4 and report['exams_checked']==17
    refuse(lambda:call('draft-add',kind='manual',question='overflow',answer='x'))
    assert len(call('draft-delete',index=99)['rows'])==99
    for action in ('start','release','stop','setting','exam-catalog','shell','sleep','prune','train'):
        refuse(lambda:call(action))
    print('PASS draft persistence, exact copy, conflicts, capacity, 4 packets, developer toggle, 17-catalog validation and no live mutations')
    # Catalog question checked only inside test; never print or persist it.
    exam_qs,_,_=c.cp.load_catalog(c.ROOT);q=next(iter(exam_qs))
    before=(state/'draft.json').read_bytes()
    refuse(lambda:call('draft-add',kind='manual',question=q,answer='fixture'))
    assert (state/'draft.json').read_bytes()==before
    print('PASS sealed question refused without revealing or storing it')
s=c.snapshot(c.ROOT);assert not s['training_enabled'];print('PASS status real engine, controls locked')
