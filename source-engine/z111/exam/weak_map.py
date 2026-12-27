"""Weak map (read-only): per character, how a save does bare, behind a no-s command, and behind an s command,
plus whether the character is loaded onto weights and how often it was taught. Also the s->H13 gradient
of any candidate lesson (used to pick lessons that push i:115:13 down or leave it alone).
Usage: python3 -I weak_map.py <checkpoint.npz> <out.json>"""
import sys, json, shutil, tempfile, collections
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
ckpt, out = Path(sys.argv[1]), Path(sys.argv[2])
import numpy as np
with np.load(ckpt, allow_pickle=False) as z: ident = json.loads(str(z['meta'].item()))['data_hash']
tmp = Path(tempfile.mkdtemp(prefix='zz-weakmap-', dir=str(REPO.parent)))
try:
    shutil.copytree(REPO / 'z111/engine', tmp / 'z111/engine'); shutil.copytree(REPO / 'src', tmp / 'src')
    run = json.loads((tmp / 'z111/engine/r12-run.json').read_text()); run['curriculum_sha256'] = ident; run['lineage'] = []
    (tmp / 'z111/engine/r12-run.json').write_text(json.dumps(run))
    sys.path[:0] = [str(tmp / 'z111/engine'), str(tmp)]
    import trainer_candidate as tc
    m, o, meta = tc.Trainer.load_neural(ckpt); E = m.edges()
    def first(prompt):
        h = {}; z = {}
        for b in prompt.encode(): h, z = m.tick(b, h, E)
        return max(range(257), key=lambda k: z.get(k, 0.))
    ch = json.loads((REPO / 'z111/curriculum/chars.json').read_text())
    taught = collections.Counter()
    for _, q, a, _ in meta['presented']: taught[bytes.fromhex(a).decode(errors='replace')] += 1
    FORMS = {'bare': ['{x}', '{x}.', ':{x}'], 'nos': ['write {x}', 'give {x}', 'the letter {x}'], 's': ['say {x}', 'show me {x}', 'it is {x}']}
    res = {}
    for g in ('one', 'two'):
        for c in ch[g]:
            b0 = c.encode()[0]
            r = {k: sum(first(f.format(x=c)) == b0 for f in fs) for k, fs in FORMS.items()}
            r['group'] = g; r['taught'] = taught[c]; r['score'] = r['bare'] + r['nos'] + r['s']
            res[c] = r
    json.dump(res, open(out, 'w'), ensure_ascii=False, indent=0)
    tot = {k: sum(v[k] for v in res.values() if v['group'] == 'one') for k in ('bare', 'nos', 's')}
    print('one-byte first-byte right of 282 each:', tot)
    print('two-byte:', {k: sum(v[k] for v in res.values() if v['group'] == 'two') for k in ('bare', 'nos', 's')}, 'of 189')
finally:
    shutil.rmtree(tmp, ignore_errors=True)
