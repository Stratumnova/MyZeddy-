"""full weight audit, every save from 0 to the latest, read-only (Zed 2026-12-25).
Usage: python3 -I z111/exam/weight_audit.py   -> records/xray/weight-audit-<last>.json and prints the findings"""
import sys, json, glob, collections, math
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'z111/engine'), str(REPO)]
import numpy as np
import trainer_candidate as tc
run = Path(tc.RUN['run_dir'])
steps = sorted(int(p.stem.split('-')[1]) for p in run.glob('joint-*.json'))
hist = collections.defaultdict(dict); kinds = {}; per = []; adam_v = {}
for s in steps:
    with np.load(run / f'neural-{s:05d}.npz', allow_pickle=False) as z:
        meta = json.loads(str(z['meta'].item()))
    m, o, _ = tc.Trainer.load_neural(run / f'neural-{s:05d}.npz')
    for k, v in m.params.items(): hist[k][s] = float(v[0])
    if s == steps[-1]:
        for k in m.params: adam_v[k] = float(o.v[k][0]) if k in o.v else None
        last_meta = meta; last_model = m
    vals = [abs(float(v[0])) for v in m.params.values()]
    per.append(dict(step=s, weights=len(m.params), width=m.width, kinds=dict(collections.Counter(k[0] for k in m.params)),
                    max=round(max(vals), 4) if vals else 0, median=round(float(np.median(vals)), 5) if vals else 0,
                    negative=sum(float(v[0]) < 0 for v in m.params.values())))
last = steps[-1]
cont = lambda b: 0x80 <= b <= 0xBF
lead = lambda b: b >= 0xC2
def kind_of(k):
    t, a, b = k.split(':')[0], int(k.split(':')[1]), int(k.split(':')[2])
    if t != 'd': return 'hidden'
    if b == 256: return 'to stop'
    if b == 32: return 'to space'
    if cont(b) and (lead(a) or cont(a)): return 'inside a character'
    if cont(b): return 'INVALID: continuation after a non-lead byte'
    if lead(a) and not cont(b): return 'INVALID: lead byte not followed by continuation'
    return 'between characters'
now = {k: h[last] for k, h in hist.items() if last in h}
groups = collections.Counter(kind_of(k) for k in now)
invalid = sorted(((k, round(v, 4)) for k, v in now.items() if kind_of(k).startswith('INVALID')), key=lambda x: -abs(x[1]))
born = {k: min(h) for k, h in hist.items()}
gone = sorted(k for k, h in hist.items() if last not in h)
signflip = [k for k, h in hist.items() if len(h) > 2 and len({math.copysign(1, v) for v in h.values() if abs(v) > 1e-6}) > 1]
frozen = [k for k, h in hist.items() if last in h and len(h) >= 5 and max(list(h.values())[-5:]) - min(list(h.values())[-5:]) < 1e-5]
growing = sorted(((k, round(h[last], 4), round(h[last] - h[min(h)], 4)) for k, h in hist.items() if last in h), key=lambda x: -abs(x[2]))[:10]
out_deg = collections.Counter(int(k.split(':')[1]) for k in now); in_deg = collections.Counter(int(k.split(':')[2]) for k in now)
mass_out = collections.Counter(); [mass_out.update({int(k.split(':')[1]): abs(v)}) for k, v in now.items()]
top = max(now.values(), key=abs) if now else 0
share_top = abs(top) / sum(abs(v) for v in now.values()) if now else 0
tiny_v = sum(1 for k, v in adam_v.items() if v is not None and v < 1e-12)
bv = last_meta.get('birth_values', {})
wake_births = [abs(v[2]) for v in bv.values() if v[1] == 'wake']; sleep_births = [abs(v[2]) for v in bv.values() if v[1] != 'wake']
# what it says when nothing has an opinion: argmax with all logits <= 0 is byte 0 (lowest index)
E = last_model.edges(); no_opinion = 0; total = 0
rows = json.loads((REPO / tc.RUN['curriculum_file']).read_text())[:last]
for _, q, a in rows[-100:]:
    h = {}; z = {}
    for b in (q + a).encode():
        h, z = last_model.tick(b, h, E); total += 1; no_opinion += (max(z.values(), default=0.) <= 0)
res = dict(saves=len(steps), last=last, timeline=per, groups=dict(groups), invalid=invalid, removed=len(gone), removed_keys=gone[:20],
           sign_flips=signflip, frozen_last_5_saves=len(frozen), frozen_examples=frozen[:10], biggest_movers=growing,
           top_weight=[max(now, key=lambda k: abs(now[k])), round(top, 4)], top_weight_share_of_all=round(share_top, 4),
           hubs_out=[(f'0x{b:02X}', n, round(mass_out[b], 3)) for b, n in out_deg.most_common(6)],
           hubs_in=[(f'0x{b:02X}' if b < 256 else 'STOP', n) for b, n in in_deg.most_common(6)],
           adam_v_tiny=tiny_v, wake_birth_max=max(wake_births, default=0), sleep_birth_max=max(sleep_births, default=0),
           hidden_units=last_model.width, stop_weights=sum(1 for k in now if k.endswith(':256')), space_out_weights=sum(1 for k in now if k.endswith(':32')),
           no_opinion_positions=f'{no_opinion}/{total}', intervene=last_meta.get('intervene', []),
           reward_note='reward level per skill: see tracker (at cap since set1)')
o = REPO / 'records/xray'; o.mkdir(parents=True, exist_ok=True)
(o / f'weight-audit-{last:05d}.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
print(json.dumps({k: v for k, v in res.items() if k != 'timeline'}, ensure_ascii=False, indent=0))
print('timeline:', [(p['step'], p['weights'], p['width'], p['max'], p['negative']) for p in per])
