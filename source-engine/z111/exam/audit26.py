"""Full audit of this repo's run (read-only): every weight at every save, its birth, its pathway type; units; per-set results
at each Sleep; H6 trace; Sleep and exam records; byte-sharing of taught 4-byte characters.
Usage: python3 -I audit26.py <last_save>   -> records/sweep/audit-<save>.json and weights-<save>.csv"""
import sys, json, csv, re, collections
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(REPO / 'z111/engine'), str(REPO)]  # REPO = the repo this tool lives in
import trainer_candidate as tc
from completion_candidate import observe
last = int(sys.argv[1]); live = Path(tc.RUN['run_dir']); OUT = REPO / 'records/sweep'; OUT.mkdir(parents=True, exist_ok=True)
plan = json.loads((REPO / tc.RUN['curriculum_file']).read_text())
sets = tc.RUN['sets']
def setname(step): return next((s['set'] for s in sets if s['start'] <= step <= s['end']), '?')
def load(s):
    m, a, b = tc.Trainer.load_neural(str(live / ('neural-%05d.npz' % s)))
    meta = next((x for x in (a, b) if isinstance(x, dict) and 'birth_values' in x), {})
    return m, meta
saves = [s for s in range(0, last + 1, 25) if (live / ('neural-%05d.npz' % s)).exists()]
f = lambda v: float(v[0])
# taught characters and their byte pairs, for pathway types
chars = {c for _, q, a in plan[:last] for c in (q + a) if c != ' '}
within = set(); firsts = set(); lasts = set()
for c in chars:
    b = c.encode(); firsts.add(b[0]); lasts.add(b[-1])
    for i in range(len(b) - 1): within.add((b[i], b[i + 1]))
def ptype(k):
    t, x, y = k.split(':'); x, y = int(x), int(y)
    if t == 'd':
        if y == 256: return 'stop'
        if y == 32: return 'space-out'
        if x == y and x < 128: return 'copy 1-byte'
        if (x, y) in within: return 'inside a character'
        if x in lasts and y in firsts: return 'character to character'
        return 'other direct'
    return {'i': 'memory input', 'o': 'memory output', 'r': 'memory loop' if x == y else 'memory link'}[t]
# 1 every weight at every save
traj = collections.defaultdict(dict); per_save = []
models = {}
for s in saves:
    m, meta = load(s); models[s] = (m, meta)
    for k, v in m.params.items(): traj[k][s] = round(f(v), 5)
    lp = [f(v) for k, v in m.params.items() if k[0] == 'r' and k.split(':')[1] == k.split(':')[2]]
    per_save.append(dict(save=s, set=setname(max(s, 1)), weights=len(m.params), units=m.width, stop=sum(k.endswith(':256') and k[0] in 'do' for k in m.params),
                         kinds=dict(collections.Counter(k[0] for k in m.params)), max_loop=round(max(lp), 4) if lp else None,
                         h6_loop=round(f(m.params['r:6:6']), 4) if 'r:6:6' in m.params else None))
mL, metaL = models[saves[-1]]; bv = metaL.get('birth_values', {})
rows = []
for k, t in traj.items():
    born = min(t); b = bv.get(k)
    rows.append(dict(key=k, type=ptype(k), first_save=born, born_lesson=b[0] if b else None, born_how=b[1] if b else None,
                     born_value=round(b[2], 5) if b else None, final=t.get(saves[-1]), alive=saves[-1] in t, **{'v%05d' % s: t.get(s, '') for s in saves}))
rows.sort(key=lambda r: (r['first_save'], r['key']))
with (OUT / ('weights-%05d.csv' % last)).open('w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
# 2 pathway counts at the last save, and births by how
ptypes = collections.Counter(r['type'] for r in rows if r['alive'])
born_how = collections.Counter((r['born_how'] or '?') for r in rows)
births_by_set = collections.Counter((setname(r['born_lesson']) if r['born_lesson'] else '?', r['born_how']) for r in rows if r['born_lesson'])
# 3 units at the last save
P = mL.params; units = []
for u in range(mL.width):
    ins = sorted([(int(k.split(':')[1]), f(v)) for k, v in P.items() if k[0] == 'i' and int(k.split(':')[2]) == u], key=lambda x: -abs(x[1]))
    outs = sorted([(int(k.split(':')[2]), f(v)) for k, v in P.items() if k[0] == 'o' and int(k.split(':')[1]) == u], key=lambda x: -abs(x[1]))
    born = min((r['born_lesson'] or 10**6) for r in rows if r['key'].startswith('o:%d:' % u) or r['key'] == 'r:%d:%d' % (u, u))
    units.append(dict(unit=u, born_lesson=born, inputs=[('%02X' % b, round(x, 3)) for b, x in ins], outputs=[('%02X' % b if b < 256 else 'STOP', round(x, 3)) for b, x in outs],
                      loop=round(f(P['r:%d:%d' % (u, u)]), 3) if 'r:%d:%d' % (u, u) in P else None,
                      links=[(k, round(f(v), 3)) for k, v in P.items() if k[0] == 'r' and k.split(':')[1] != k.split(':')[2] and int(k.split(':')[1]) == u]))
# 4 per-group results at each Sleep save
def groups_at(s):
    m, _ = models[s]; E = m.edges(); g = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0])
    for skill, q, a in plan[:s]:
        seq = list(q.encode()) + list(a.encode()) + [256]; p = len(q.encode()); h = {}
        for t in range(len(seq) - 1):
            h, z = m.tick(seq[t], h, E); gb = max(range(257), key=lambda k: z.get(k, 0.))
            if t >= p - 1:
                g[skill][0] += 1; ok = gb == seq[t + 1]; g[skill][1] += ok
                if t == p - 1: g[skill][2] += ok
                if t == len(seq) - 3: g[skill][3] += ok
                if t == len(seq) - 2: g[skill][4] += ok
        g[skill][5] += 1
    return {k: dict(n=v[5], bytes_right=round(100 * v[1] / v[0], 1), lead=v[2], last=v[3], stop=v[4]) for k, v in g.items()}
results = {s: groups_at(s) for s in saves if s % 100 == 0 and s > 0}
# 5 H6 latch test at the last save
E = mL.edges(); h = {}; h6 = []
for b in list('\U0001240d'.encode()) + list(b'aaaaaa'): h, z = mL.tick(b, h, E); h6.append(round(h.get(6, 0.), 3))
# 6 Sleep and exam records
trk = {}
for s in saves:
    p = REPO / 'records/tracker' / ('tracker-%05d.md' % s)
    if s % 100 == 0 and s and p.exists():
        t = p.read_text(); i = t.find('## Sleep'); trk[s] = t[i:].split('\n', 2)[1] if i >= 0 else ''
exams = {}
for s in saves:
    p = Path(str(live) + '-exam') / ('exam-g1-%05d.md' % s)
    if p.exists(): exams[s] = [l[2:] for l in p.read_text().splitlines() if l.startswith('- ')]
# 7 byte sharing of taught 4-byte characters
c4 = sorted(c for c in chars if len(c.encode()) == 4)
share = dict(count=len(c4), second_bytes=dict(collections.Counter('%02X' % c.encode()[1] for c in c4)),
             first_three_shared=sum(1 for c in c4 if sum(1 for d in c4 if d.encode()[:3] == c.encode()[:3]) > 1),
             last_byte_shared=sum(1 for c in c4 if sum(1 for d in c4 if d.encode()[-1] == c.encode()[-1]) > 1))
out = dict(last_save=saves[-1], saves=per_save, pathways=dict(ptypes), born_how=dict(born_how), births_by_set={f'{a}/{b}': n for (a, b), n in births_by_set.items()},
           units=units, results=results, h6_after_4byte_then_aaaaaa=h6, sleeps=trk, exams=exams, four_byte_sharing=share,
           sets=[dict(s, kinds=dict(collections.Counter(r[0] for r in plan[s['start'] - 1:s['end']]))) for s in sets if s['end'] <= last])
(OUT / ('audit-%05d.json' % last)).write_text(json.dumps(out, ensure_ascii=False, indent=1))
print('audit', last, 'weights', len(rows), 'alive', sum(r['alive'] for r in rows), 'pathways', dict(ptypes))
