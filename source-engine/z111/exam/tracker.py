"""Tracker for this repo's run, every 25 lessons, read-only on the run (Zed 2026-12-24).
Writes one line per save to records/tracker/tracker.jsonl and a short tracker-<step>.md beside it:
  births      every weight born since the last save, with its birth value, and the largest births so far
  big         the largest weights now (the s->H13 lesson: watch anything far above the rest)
  latch       hidden units above 0.9 for most of a lesson in most lessons (the H13 lesson) -> ALARM
  reward      reward level per skill, and how many sit at the 25% cap -> FLAG
  steep       empty / space-only answers this set, and intervene flags (5 per set)
  stop        lessons whose stop is the top choice after a correct answer (forced), and free answers that stop cleanly
Usage: python3 -I z111/exam/tracker.py <step> [run folder]"""
import sys, json
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'z111/engine'), str(REPO)]
import numpy as np
import trainer_candidate as tc
from completion_candidate import observe
from governance_checkpoint import load as gload
S = tc.SETTINGS
step = int(sys.argv[1]); root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(tc.RUN['run_dir'])
f = root / f'neural-{step:05d}.npz'
m, _, meta = tc.Trainer.load_neural(f); E = m.edges()
reward, _, _ = gload(root / f'governance-{step:05d}.json', f, step, m.params)
items = [(bytes.fromhex(q), bytes.fromhex(a)) for _, q, a, _ in meta['presented']]
bv = meta.get('birth_values', {})
births = sorted(([k, *v] for k, v in bv.items() if step - 25 < v[0] <= step), key=lambda x: -abs(x[3]))
biggest_births = sorted(([k, *v] for k, v in bv.items()), key=lambda x: -abs(x[3]))[:5]
w = sorted(((k, float(v[0])) for k, v in m.params.items()), key=lambda x: -abs(x[1]))
med = float(np.median([abs(v) for _, v in w])) if w else 0.
# latch: per lesson, share of positions where each unit is above the activation line
lat = {}; A = S['latch_alarm']['activation']; share = S['latch_alarm']['share_of_lessons']
stop_forced = stop_free = right = 0
for q, a in items:
    h = {}; z = {}; seen = {}; n = 0
    for b in q: h, z = m.tick(b, h, E); n += 1; [seen.__setitem__(j, seen.get(j, 0) + (abs(x) > A)) for j, x in h.items()]
    for b in a:
        h, z = m.tick(b, h, E); n += 1; [seen.__setitem__(j, seen.get(j, 0) + (abs(x) > A)) for j, x in h.items()]
    for j, c in seen.items():
        if c > n / 2: lat[j] = lat.get(j, 0) + 1
    stop_forced += max(range(257), key=lambda k: z.get(k, 0.)) == 256
    o = observe(m, q, len(a) + 8); right += o.raw == a; stop_free += o.raw == a and o.terminated
latched = sorted(([f'H{j}', c, round(c / max(1, len(items)), 3)] for j, c in lat.items() if c > share * len(items)), key=lambda x: -x[1])
levels = {}
for (sk, _), v in reward.state.items():
    if sk not in levels or v['step'] > levels[sk][0]: levels[sk] = (v['step'], v['level'])
at_cap = sorted(sk for sk, (_, lv) in levels.items() if abs(lv) >= S['reward_cap_pct'])
steep_now = reward.steep_count(step)
row = dict(step=step, set=(step - 1) // S['set_length'] + 1, weights=len(m.params), memory=sum(k[0] == 'r' for k in m.params),
           births=len(births), largest_births_now=births[:5], largest_births_ever=biggest_births,
           biggest_weights=[[k, round(v, 6)] for k, v in w[:5]], median_abs_weight=round(med, 6),
           latch_alarm=latched, reward_levels={k: v[1] for k, v in sorted(levels.items())}, reward_at_cap=at_cap,
           steep_in_set=steep_now, intervene=meta.get('intervene', []),
           stop_top_after_correct_forced=stop_forced, free_right=right, free_right_and_stopped=stop_free, lessons=len(items),
           stop_share=S['stop_share'], space_share=S['space_share'])
out = REPO / 'records/tracker'; out.mkdir(parents=True, exist_ok=True)
with (out / 'tracker.jsonl').open('a') as fh: fh.write(json.dumps(row, ensure_ascii=False) + '\n')
flags = []
if latched: flags.append(f'LATCH ALARM: {", ".join(f"{u} in {c} of {len(items)} lessons" for u, c, _ in latched)}')
if at_cap: flags.append(f'REWARD AT CAP (25%): {", ".join(at_cap)}')
if meta.get('intervene'): flags.append(f'INTERVENE: {len(meta["intervene"])} empty/space-only answers past the cap of {S["steep_hit_cap_per_set"]} this run')
md = [f'# {tc.RUN["run_id"]} tracker at lesson {step} (set{row["set"]}, seed {meta.get("seed")})', '',
      f'weights {row["weights"]} (memory {row["memory"]}), born since last save {row["births"]}',
      f'largest birth so far: {biggest_births[0][0]} = {biggest_births[0][3]:+.6f} at lesson {biggest_births[0][1]}' if biggest_births else 'no births yet',
      f'biggest weights now: ' + ', '.join(f'{k} {v:+.3f}' for k, v in w[:5]) + f' (median size {med:.4f})',
      f'free answers right {right}/{len(items)}, right and stopped {stop_free}/{len(items)}, stop top after a correct answer {stop_forced}/{len(items)}',
      f'steep hits this set {steep_now}/{S["steep_hit_cap_per_set"]}', '', '**Flags:** ' + ('; '.join(flags) if flags else 'none')]
(out / f'tracker-{step:05d}.md').write_text('\n'.join(md) + '\n'); print('\n'.join(md))

# ---- added 2026-12-25 (Zed): the report sections GPT listed as missing -------------------------------------------
from maintenance_candidate import birth_protected
import collections as _c
full = json.loads((REPO / 'z111/curriculum/reference/full-character-list.json').read_text())
c666 = json.loads((REPO / 'z111/curriculum/reference/chars666.json').read_text())
P = set(m.params); outs = {int(k.split(':')[2]) for k in P if k[0] in 'do'}
def loaded(chars):
    n = 0
    for c in chars:
        if c == ' ': continue
        b = list(c.encode()); n += b[0] in outs and all(f'd:{x}:{y}' in P for x, y in zip(b, b[1:]))
    return n
acq = {f'{n}-byte': loaded(v) for n, v in full.items()}; acq['666'] = loaded([c for v in c666.values() for c in v])
prevf = root / f'neural-{step - 25:05d}.npz'; deaths = []; prev_acq = None
if prevf.exists():
    pm, _, pmeta = tc.Trainer.load_neural(prevf)
    gone = sorted(set(pm.params) - P)
    pruned = (meta.get('last_maintenance') or {}).get('pruned', 0)
    deaths = [dict(key=k, last_value=round(float(pm.params[k][0]), 5), reason='pruned at maintenance (use rule)' if pruned else 'removed by a rolled-back or structural change') for k in gone]
pos = sum(float(v[0]) > 0 for v in m.params.values()); neg = sum(float(v[0]) < 0 for v in m.params.values())
prot = birth_protected(meta) & P
ages = _c.Counter()
for k in P:
    b = bv.get(k, [0])[0] or 0; a = step - b
    ages['0-25' if a <= 25 else '26-100' if a <= 100 else '101-300' if a <= 300 else '300+'] += 1
units = {}
for j in range(m.width):
    ins = sorted(((k, round(float(m.params[k][0]), 4)) for k in P if k[0] == 'i' and k.endswith(f':{j}')), key=lambda x: -abs(x[1]))
    outs_j = sorted(((k, round(float(m.params[k][0]), 4)) for k in P if k[0] == 'o' and k.split(':')[1] == str(j)), key=lambda x: -abs(x[1]))
    loop = f'r:{j}:{j}'
    units[f'H{j}'] = dict(fed_by=[('space' if int(k.split(':')[1]) == 32 else chr(int(k.split(':')[1])) if 32 < int(k.split(':')[1]) < 127 else hex(int(k.split(':')[1])), v) for k, v in ins],
                          pushes=[(chr(int(k.split(':')[2])) if 32 <= int(k.split(':')[2]) < 127 else ('STOP' if int(k.split(':')[2]) == 256 else hex(int(k.split(':')[2]))), v) for k, v in outs_j],
                          self_loop=round(float(m.params[loop][0]), 4) if loop in P else None, latched_lessons=lat.get(j, 0))
rmap = sorted(((k, round(float(m.params[k][0]), 4)) for k in P if k[0] == 'r'), key=lambda x: x[0])
def show(bs):
    return ''.join('∅' if b == 0 else chr(b) if 32 <= b < 127 else '·' for b in bs) if bs else '(nothing)'
samples = []
for q, a in items[-5:]:
    o_ = observe(m, q, len(a) + 8)
    txt = o_.raw.decode('utf-8', 'replace').replace('\x00', '∅')
    samples.append(dict(question=q.decode('utf-8', 'replace'), expected=a.decode('utf-8', 'replace'), answer=txt if txt is not None else show(o_.raw),
                        stopped=o_.terminated, blanks=o_.raw.count(0)))
row.update(positive=pos, negative=neg, deaths=deaths, protected=len(prot), ages=dict(ages), specialists=units, memory_map=rmap,
           acquisition=acq, generated=samples)
with (out / 'tracker.jsonl').open('a') as fh: fh.write(json.dumps(dict(step=step, extra=True, **{k: row[k] for k in ('positive', 'negative', 'deaths', 'protected', 'ages', 'specialists', 'memory_map', 'acquisition', 'generated')}), ensure_ascii=False) + '\n')
md += ['', '## Weights', f'positive {pos}, negative {neg}; protected (born less than two Sleeps ago) {len(prot)}; ages ' + ', '.join(f'{k}: {v}' for k, v in sorted(ages.items())),
       f'deaths since last save: {len(deaths)}' + (''.join(f"\n- {d['key']} (was {d['last_value']:+.4f}): {d['reason']}" for d in deaths[:10])),
       '', '## Characters loaded', ', '.join(f'{k} {v}' for k, v in acq.items()) + f" (of 94, 73, 119, 141; 666 new)",
       '', '## Memory units (specialists)']
for u, d in units.items():
    md.append(f"- {u}: fed by {', '.join(f'{a} {v:+.3f}' for a, v in d['fed_by']) or '-'}; pushes {', '.join(f'{a} {v:+.3f}' for a, v in d['pushes']) or '-'}; self-loop {d['self_loop']}; on most of a lesson in {d['latched_lessons']} lessons")
md += ['', '## Memory links', ', '.join(f'{k} {v:+.3f}' for k, v in rmap) or 'none', '', '## What it writes (last 5 lessons, free running; ∅ = byte 0x00, no opinion)']
for s in samples: md.append(f"- `{s['question']}` -> `{s['answer']}`{' (stopped)' if s['stopped'] else ''} (expected `{s['expected']}`)")
if step % 100 == 0:
    log = root.parent / (root.name + '.launch.log'); sl = None
    for line in open(log):
        if line.startswith('{') and f'"step": {step},' in line[:20]:
            d = json.loads(line); sl = next((x for x in d.get('last_sleep', []) if x.get('step') == step), sl)
    if sl:
        o_ = sl.get('ordinary') or {}; st = sl.get('structural') or {}
        md += ['', f'## Sleep {step}', f"kept: {sl.get('accepted')}; ordinary {'kept' if o_.get('accepted') else 'rolled back'} (+{len(o_.get('added', []))}: {', '.join(o_.get('added', [])[:12])}); "
               f"memory trials: " + '; '.join(f"level {a['level']} +{a['added']} loss {a['loss']:.4f} {'KEPT' if a['accepted'] else 'rejected'}" for a in st.get('attempts', []))]
(out / f'tracker-{step:05d}.md').write_text('\n'.join(md) + '\n')
