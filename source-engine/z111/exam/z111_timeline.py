"""timeline for the research packet: per save, weights, units, loss, characters loaded by byte size, memory links.
Usage: python3 -I z111/exam/z111_timeline.py -> records/xray/timeline.json"""
import sys, json
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'z111/engine'), str(REPO)]
import trainer_candidate as tc
run = Path(tc.RUN['run_dir'])
full = json.loads((REPO / 'z111/curriculum/reference/full-character-list.json').read_text())
loss = {}
for l in open(run.parent / (run.name + '.launch.log')):
    if l.startswith('{'):
        d = json.loads(l); loss[d['step']] = d['loss']
out = []
for s in sorted(int(p.stem.split('-')[1]) for p in run.glob('joint-*.json')):
    m, _, _ = tc.Trainer.load_neural(run / f'neural-{s:05d}.npz'); P = set(m.params)
    outs = {int(k.split(':')[2]) for k in P if k[0] in 'do'}
    loaded = {}
    for n, cs in full.items():
        c_ = 0
        for c in cs:
            if c == ' ': continue
            b = list(c.encode())
            c_ += b[0] in outs and all(f'd:{x}:{y}' in P for x, y in zip(b, b[1:]))
        loaded[n] = c_
    mem = {k: round(float(v[0]), 4) for k, v in m.params.items() if k[0] == 'r'}
    out.append(dict(step=s, weights=len(P), units=m.width, loss=loss.get(s), loaded=loaded, loaded_total=sum(loaded.values()),
                    memory_links=len(mem), most_negative_loop=min(mem.values()) if mem else None,
                    top=round(max(abs(float(v[0])) for v in m.params.values()), 4) if P else 0))
(REPO / 'records/xray/timeline.json').write_text(json.dumps(out, indent=0))
for r in out: print(r['step'], r['weights'], r['units'], r['loss'] and round(r['loss'], 4), r['loaded'], r['loaded_total'], r['memory_links'], r['most_negative_loop'])
