import hashlib,json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
import companion as c,exchange as e
def refuse(fn):
    try:fn()
    except (ValueError,KeyError):return
    raise AssertionError('expected refusal')
with tempfile.TemporaryDirectory(prefix='zb-exchange-test-') as d:
    state=Path(d)
    def call(a,**kw):return c.dispatch(a,kw,state_dir=state)
    rows=[['manual','fixture-pack-alpha',' x '],['manual','fixture-pack-beta',' ']]
    md=e.pack_md(rows)
    assert e.parse_pack(md)==rows
    refuse(lambda:e.parse_pack('just some random Markdown'))
    refuse(lambda:e.parse_pack(md+'\n'+md))
    refuse(lambda:e.parse_pack(md.replace('zeddy-lessons-v1','unknown-schema')))
    refuse(lambda:call('draft-import',markdown=md))
    check=call('import-check',markdown=md)
    refuse(lambda:call('draft-import',markdown=md,approved_sha256='wrong'))
    assert call('draft-import',markdown=md,approved_sha256=check['sha256'])['rows']==rows
    assert e.parse_pack(call('draft-export')['markdown'])==rows
    # Identical repeats are allowed, conflicting answers are not (unless existing owner-approved policy allows them).
    check=call('import-check',markdown=md)
    assert len(call('draft-import',markdown=md,approved_sha256=check['sha256'])['rows'])==4
    refuse(lambda:call('import-check',markdown=e.pack_md([['manual','fixture-pack-alpha','wrong']])))
    exam_qs,_,_=c.cp.load_catalog(c.ROOT)
    refuse(lambda:call('import-check',markdown=e.pack_md([['manual',next(iter(exam_qs)),'sealed fixture']])))
    print('PASS Markdown exact whitespace, schema, preview approval, repeat, conflict and sealed refusal')
    old=e.history(c.ROOT);reserved={r[1] for r in old}|exam_qs
    v=call('generate-check',count=25,bytes='all',style='plain')
    q=[r[1] for r in v['rows']];assert len(set(q))==25 and not set(q)&reserved
    refuse(lambda:call('draft-generate',count=25,bytes='all',style='plain',approved_sha256='stale'))
    a=call('draft-generate',count=25,bytes='all',style='plain',approved_sha256=v['sha256'])
    assert len(a['rows'])==29
    v2=call('generate-check',count=1,bytes='all',style='plain')
    assert v2['rows'][0][1] not in q
    refuse(lambda:call('generate-check',count=100,bytes='all',style='plain'))
    with tempfile.TemporaryDirectory(prefix='zb-exchange-set-') as empty:
        batch=c.dispatch('generate-check',dict(count=100,bytes='all',style='plain'),state_dir=Path(empty))
        assert len({r[1] for r in batch['rows']})==100
        refuse(lambda:c.dispatch('generate-check',dict(count=100,bytes='1',style='plain'),state_dir=Path(empty)))
    print('PASS generator 1/25/100, unique, historical exclusions, digest approval and capacity')
    for phase in ('pre','during','post'):
        rep=call('run-report',phase=phase);assert 'zeddy-run-report-v1' in rep['markdown'] and rep['filename'].endswith('.md')
    print('PASS all three report labels before birth')
# Mock a real commit chain without training or a real run.
import numpy as np
with tempfile.TemporaryDirectory(prefix='zb-exchange-report-') as d:
    root=Path(d)/'fixture';root.mkdir()
    cfg={'run_dir':str(root),'run_id':'fixture'};parent=None
    for step in (0,25):
        neural=root/f'neural-{step:05d}.npz';gov=root/f'governance-{step:05d}.json'
        np.savez(neural,meta=json.dumps({'step':step,'mailbox_report':{'step':step,'weights':step,'loss':5.5,'raw_exam_question':'NEVER EXPORT'}}))
        gov.write_text('{}')
        j=root/f'joint-{step:05d}.json'
        j.write_text(json.dumps(dict(run_id='fixture',step=step,checkpoint=neural.name,governance=gov.name,neural_sha=e.sha(neural),governance_sha=e.sha(gov),parent=parent)))
        parent=e.sha(j)
    r=e.checkpoint_reports(Path(d),cfg);assert len(r)==2 and r[-1]['weights']==25 and 'NEVER EXPORT' not in json.dumps(r)
    gov.write_text('changed');refuse(lambda:e.checkpoint_reports(Path(d),cfg))
    print('PASS committed checkpoint hashes, numeric report, text exclusion and tamper refusal')
