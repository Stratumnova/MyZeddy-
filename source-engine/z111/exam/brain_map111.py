"""brain map (Zed 2026-12-25), read-only on one save: every weight against every lesson it has seen.
For each lesson (teacher forced): which weights carry the signal to each answer byte, and which bytes are right.
For each weight: birth lesson and set, kind, value history over every save, how many lessons use it, how many right bytes it backs.
Usage: python3 -I z111/exam/brain_map111.py <step>  -> records/xray/brain-map-<step>.json (+ a summary printed)"""
import sys, json, collections
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'z111/engine'), str(REPO)]
import numpy as np
import trainer_candidate as tc
step = int(sys.argv[1]); run = Path(tc.RUN['run_dir'])
m, _, meta = tc.Trainer.load_neural(run / f'neural-{step:05d}.npz'); E = m.edges()
rows = json.loads((REPO / tc.RUN['curriculum_file']).read_text())[:step]
sets = tc.RUN['sets']
set_of = lambda l: next((s['set'] for s in sets if s['start'] <= l <= s['end']), '?')
cont = lambda b: 0x80 <= b <= 0xBF
def kind(k):
    t = k[0]; a, b = int(k.split(':')[1]), int(k.split(':')[2])
    if t == 'i': return 'memory: byte -> unit'
    if t == 'r': return 'memory: unit -> unit' + (' (self-loop)' if a == b else '')
    if t == 'o': return 'memory: unit -> byte'
    if b == 256: return 'to stop'
    if b == 32: return 'to space'
    return 'inside a character' if cont(b) else 'between characters'
# value history across saves
hist = collections.defaultdict(dict)
for s in sorted(int(p.stem.split('-')[1]) for p in run.glob('joint-*.json')):
    if s > step: continue
    with np.load(run / f'neural-{s:05d}.npz', allow_pickle=False) as z:
        for key in z.files:
            if ':' in key and not key.startswith(('m_', 'v_')) and z[key].shape == (1,): hist[key][s] = round(float(z[key][0]), 5)
use = collections.Counter(); backs = collections.Counter(); lessons = []
for i, (skill, q, a) in enumerate(rows, 1):
    seq = list(q.encode()) + list(a.encode()) + [256]; p = len(q.encode())
    h = {}; prev = {}; right = 0; used = set()
    for t in range(len(seq) - 1):
        b = seq[t]; prev = h; h, z = m.tick(b, prev, E)
        if t < p - 1: continue
        tgt = seq[t + 1]; top = max(range(257), key=lambda k: z.get(k, 0.))
        carry = [f'd:{b}:{tgt}'] + [f'o:{j}:{tgt}' for j in h] + [f'i:{b}:{j}' for j in h] + [f'r:{j}:{k}' for j in prev for k in h]
        carry = [k for k in carry if k in m.params]
        used.update(carry); ok = top == tgt; right += ok
        if ok: backs.update(carry)
    use.update(used)
    lessons.append(dict(lesson=i, set=set_of(i), skill=skill, answer=a, targets=len(seq) - p, right=right, weights_used=sorted(used)))
bv = meta.get('birth_values', {})
weights = {}
for k, v in m.params.items():
    b = bv.get(k, [None, None, None])
    weights[k] = dict(kind=kind(k), value=round(float(v[0]), 5), born=b[0], born_as=b[1], birth_value=b[2], born_in=set_of(b[0]) if b[0] else 'birth',
                      lessons_using=use[k], right_bytes_backed=backs[k], history=hist.get(k, {}))
# summaries
per_set = collections.defaultdict(lambda: dict(born=0, kinds=collections.Counter(), right=0, targets=0))
for w in weights.values():
    s = per_set[w['born_in']]; s['born'] += 1; s['kinds'][w['kind']] += 1
for L in lessons: per_set[L['set']]['right'] += L['right']; per_set[L['set']]['targets'] += L['targets']
summary = {s: dict(born=v['born'], kinds=dict(v['kinds']), right_bytes=f"{v['right']}/{v['targets']}") for s, v in sorted(per_set.items())}
unused = [k for k, w in weights.items() if w['lessons_using'] == 0]
workhorses = sorted(weights.items(), key=lambda kv: -kv[1]['right_bytes_backed'])[:10]
memory = {k: w for k, w in weights.items() if w['kind'].startswith('memory')}
out = dict(step=step, weights=len(weights), units=m.width, per_set=summary, unused=unused,
           workhorses=[(k, w['kind'], w['value'], w['lessons_using'], w['right_bytes_backed'], w['born_in']) for k, w in workhorses],
           memory={k: dict(value=w['value'], born=w['born'], born_as=w['born_as'], used=w['lessons_using'], history=w['history']) for k, w in memory.items()},
           kinds=dict(collections.Counter(w['kind'] for w in weights.values())), weights_detail=weights, lessons=lessons)
o = REPO / 'records/xray'; o.mkdir(parents=True, exist_ok=True)
(o / f'brain-map-{step:05d}.json').write_text(json.dumps(out, ensure_ascii=False))
print(json.dumps({k: out[k] for k in ('step', 'weights', 'units', 'per_set', 'kinds', 'workhorses')}, ensure_ascii=False, indent=0))
print('unused weights', len(unused), unused[:12])
for k, w in sorted(memory.items()): print('memory', k, w['value'], 'born', w['born'], w['born_as'], 'used in', w['lessons_using'], 'lessons; history', list(w['history'].items())[-4:])
