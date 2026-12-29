"""Manually assembled synthetic checkpoint fixture. Does not call any training, optimizer step, or Sleep."""
import json,sys,tempfile,shutil
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'pet/src/main/python'))
import mobile_control as mc,portable_bridge as pb
from mobile_xray import character_row
v=character_row('😁',1,1,{240,159,152},{240,159,152,129})
assert v['utf8_bytes']==[240,159,152,129] and v['connected_input_bytes']==[240,159,152] and v['missing_input_bytes']==[129]
assert v['connected_output_bytes']==v['utf8_bytes'] and not v['missing_output_bytes']
with tempfile.TemporaryDirectory(prefix='zb-xray-fixture-') as d:
    base=Path(d)
    for f in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/f,base/f)
    def ok(route,**a):
        r=json.loads(pb.request(str(base),route,json.dumps(a)));assert r['ok'],(route,r);return r['data']
    import zipfile
    b=ok('scan-create');assert b['snapshots']==1
    with zipfile.ZipFile(base/'observatory-export.zip') as z:
        assert z.namelist()==['scan.json'];x=json.loads(z.read('scan.json'));assert x['snapshots'][0]['unborn'] and not x['snapshots'][0]['pathways']
    mc.FINAL_LAUNCH_APPROVED=True
    ok('owner-authorize',confirm=True);ok('draft-first',replace=True)
    p=ok('queue-preview');ok('queue-add',approved_sha256=p['sha256'])
    p=ok('release-preview');ok('release-execute',approval=p['approval'])
    mc.FINAL_LAUNCH_APPROVED=False
    import trainer_candidate as tc
    t=tc.Trainer();rows=t.bind_curriculum();rd=base/'workspace/runs/zeddybase';rd.mkdir()
    parent=t.save(rd)
    # Inject a known tiny graph, not learned data. Never step the optimizer.
    q=rows[0][1].encode();a=rows[0][2].encode();key=f'd:{q[-1]}:{a[0]}'
    t.model.params[key]=np.array([.123]);t.opt.m[key]=np.zeros(1);t.opt.v[key]=np.zeros(1)
    stop=f'd:{a[-1]}:256';t.model.params[stop]=np.array([-.02]);t.opt.m[stop]=np.zeros(1);t.opt.v[stop]=np.zeros(1)
    t.meta['step']=25;t.opt.step=25
    t.items={i+1:(r[1].encode(),r[2].encode(),None) for i,r in enumerate(rows[:25])}
    t.save(rd,parent)
    r=ok('xray-brain');assert r['step']==25 and r['weights']==2 and r['eos_edges']==1 and r['negative']==1,r
    h=ok('xray-weight-history',key=key)['history'];assert h[0]['weight'] is None and h[1]['weight']==.123,h
    c=ok('xray-characters');assert c['characters'] and c['inputs'],c
    a=ok('xray-answers');assert len(a['answers'])==25 and 'forced_eos_margin' in a['answers'][0],a
    for v in a['answers']:
        assert len(v['byte_positions'])==len(v['target'].encode()) and 0<=v['ordered_prefix_bytes']<=len(v['byte_positions'])
        assert v['exact']==(v['exact_bytes'] and v['eos'])
        assert v['premature_stop']==(v['eos'] and len(bytes.fromhex(v['answer_hex']))<len(v['target'].encode()))
    assert ok('xray-history')['checkpoints'][-1]['step']==25
    (rd/'sleep-xray.jsonl').write_text(json.dumps(dict(event='cycle_start',step=100,weights=2,secret='not an allowed field value'))+'\n')
    e=ok('xray-sleep')['events'][0];assert e['event']=='cycle_start' and e['secret'] is None,e
    assert not ok('xray-exam')['available']
    b=ok('scan-create');assert b['snapshots']==2
    with zipfile.ZipFile(base/'observatory-export.zip') as z:
        assert z.namelist()==['scan.json'];x=json.loads(z.read('scan.json'));assert x['snapshots'][1]['weights']==2 and x['snapshots'][1]['pathways'][0]['family']=='d' and x['snapshots'][1]['xray']['presented']==25
        detail=x['snapshots'][1]['xray'];assert len(detail['bytes'])==256 and len(detail['answers'])==25 and 'question' not in detail['answers'][0] and not detail['answer_scope']['includes_text']
        assert x['sleep']['events'][0]['secret'] is None
    ok('scan-create',include_answers=True)
    with zipfile.ZipFile(base/'observatory-export.zip') as z:
        x=json.loads(z.read('scan.json'));assert x['snapshots'][1]['xray']['answers'][0]['question']==rows[0][1] and x['snapshots'][1]['xray']['answer_scope']['includes_text']
    assert not (base/mc.TICKET).exists()
print('PASS: manually assembled 0/25 fixture, pathway/EOS/weight history/characters/answers/Sleep/X-ray outputs; zero training')
