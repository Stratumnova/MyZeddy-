"""Character X-ray (read-only): which wake-up characters a save can give back on its own.
For every character in chars.json and w002-usable.json it asks three short copy commands and records whether the free
answer (no help, with the stop) is exactly the character. A character counts as known when 2 of 3 are right.
Usage: python3 -I char_xray.py <checkpoint.npz> <data_hash of that save> <out.json>
(It runs from a scratch copy of the engine so the run's own plan lock is never touched.)"""
import sys, json, shutil, tempfile, os
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
ckpt, ident, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
tmp = Path(tempfile.mkdtemp(prefix='zz-charxray-', dir=str(REPO.parent)))
try:
    shutil.copytree(REPO / 'z111/engine', tmp / 'z111/engine'); shutil.copytree(REPO / 'src', tmp / 'src')
    run = json.loads((tmp / 'z111/engine/r12-run.json').read_text()); run['curriculum_sha256'] = ident; run['lineage'] = []
    (tmp / 'z111/engine/r12-run.json').write_text(json.dumps(run))
    sys.path[:0] = [str(tmp / 'z111/engine'), str(tmp)]
    import trainer_candidate as tc
    from completion_candidate import observe
    m, _, _ = tc.Trainer.load_neural(ckpt); E = m.edges()
    def forced(prompt, ans):
        a = list(ans.encode()) + [256]; h = {}; z = {}
        for b in prompt.encode(): h, z = m.tick(b, h, E)
        r = []
        for i, t in enumerate(a):
            r.append(max(range(257), key=lambda k: z.get(k, 0.)) == t)
            if i < len(a) - 1: h, z = m.tick(t, h, E)
        return r
    ch = json.loads((REPO / 'z111/curriculum/chars.json').read_text())
    groups = {k: list(v) for k, v in ch.items()}
    groups['w002-new'] = [r[0] for r in json.loads((REPO / 'z111/curriculum/w002-usable.json').read_text())]
    res = {}
    for g, cs in groups.items():
        for c in cs:
            if c in res: continue
            right = starts = fr = ff = 0; said = []
            for p in (f'copy this: {c}', f'Copy the character {c}', f'Repeat the character {c}'):
                o = observe(m, p.encode(), 12); right += o.raw == c.encode() and o.terminated
                starts += o.raw.startswith(c.encode()); said.append(o.raw[:8].decode('utf-8', 'replace'))
                r = forced(p, c); fr += all(r[:-1]); ff += r[0]
            res[c] = dict(group=g, bytes=len(c.encode()), right=right, starts=starts, forced_bytes=fr, forced_first=ff, pathway=fr >= 2, known=right >= 2, gives=starts >= 2, said=said)
    summ = {}
    for c, r in res.items():
        s = summ.setdefault(r['group'], dict(free=0, pathway=0, first_byte=0, n=0)); s['free'] += r['known']; s['pathway'] += r['pathway']; s['first_byte'] += r['forced_first'] >= 2; s['n'] += 1
    out.write_text(json.dumps(dict(checkpoint=str(ckpt), summary=summ, chars=res), ensure_ascii=False, indent=0))
    print(json.dumps(summ))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
