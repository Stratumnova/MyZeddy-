import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
import companion as c
def refuse(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('expected refusal')
with tempfile.TemporaryDirectory(prefix='zb-queue-test-') as d:
    state=Path(d)
    def a(action,**kw):return c.dispatch(action,kw,state_dir=state)
    refuse(lambda:a('queue-preview'))
    a('draft-first');j=a('queue-preview')
    refuse(lambda:a('queue-add',approved_sha256='stale'))
    a('queue-add',approved_sha256=j['sha256'])
    first=a('queue-info')['sets'][0];assert first['start']==1 and first['end']==100
    refuse(lambda:a('draft-first'))
    for _ in range(3):
        g=a('generate-check',count=100,bytes='all',style='plain')
        a('draft-generate',count=100,bytes='all',style='plain',approved_sha256=g['sha256'])
        p=a('queue-preview');a('queue-add',approved_sha256=p['sha256'])
    q=a('queue-info');assert q['count']==4 and q['through']==400 and q['held'] and not q['execution_enabled']
    assert a('queue-check')['count']==400
    ids=[e['id'] for e in q['sets']]
    assert len({r[1] for e in a('draft')['queue'] for r in e['rows']})==400
    refuse(lambda:a('queue-move',id=ids[1],direction=-1))
    refuse(lambda:a('queue-remove',id=ids[0],confirm=True,restore=False))
    a('queue-move',id=ids[2],direction=-1)
    assert a('queue-info')['sets'][1]['id']==ids[2]
    g=a('generate-check',count=100,bytes='all',style='plain')
    a('draft-generate',count=100,bytes='all',style='plain',approved_sha256=g['sha256'])
    refuse(lambda:a('queue-preview'))
    refuse(lambda:a('queue-mode',mode='sequence'))
    a('queue-mode',mode='sequence',confirm=True)
    assert a('queue-info')['mode']=='sequence' and a('queue-info')['held']
    refuse(lambda:a('queue-hold',held=False))
    saved=a('queue-get',id=ids[3]);assert 'zeddy-lessons-v1' in a('queue-export',id=ids[3])['markdown']
    refuse(lambda:a('queue-remove',id=ids[3],confirm=True,restore=True))
    a('queue-remove',id=ids[3],confirm=True,restore=False)
    assert a('draft')['removed_queue'][0]==saved
    assert a('queue-info')['count']==3 and a('queue-info')['held']
    refuse(lambda:a('rollback',step=25))
    refuse(lambda:a('start'))
    print('PASS four sets/400 unique questions, queue digest, pinned Set 1, reorder, fifth refusal, mode confirmation, hold, archive preservation, export, no launch/rollback')
