"""Full brain sweep of this repo's run at one save (read-only). Usage: python3 -I sweep26.py <step> [compare_run_dir]"""
import sys, json, collections
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(REPO / 'z111/engine'), str(REPO)]  # REPO = the repo this tool lives in
import trainer_candidate as tc
from completion_candidate import observe
step = int(sys.argv[1]); live = Path(tc.RUN['run_dir']); cmp_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else None
rows = json.loads((REPO / tc.RUN['curriculum_file']).read_text())[:step]
def load(d, s): return tc.Trainer.load_neural(str(d / ('neural-%05d.npz' % s)))[0]
m = load(live, step); P = m.params; E = m.edges()
f = lambda x: float(x[0])
hexb = lambda b: 'STOP' if b == 256 else (chr(b) if 32 < b < 127 else '%02X' % b)
out = {}
# 1 weights by kind and size
kinds = collections.Counter(k[0] for k in P); vals = sorted(abs(f(v)) for v in P.values())
out['weights'] = dict(total=len(P), units=m.width, by_kind=dict(kinds), positive=sum(f(v) > 0 for v in P.values()),
                      median=round(vals[len(vals) // 2], 4), biggest=[(k, round(f(P[k]), 3)) for k in sorted(P, key=lambda k: -abs(f(P[k])))[:10]])
# 2 stop and space
out['stop'] = {k: round(f(v), 4) for k, v in P.items() if k[0] in 'do' and k.endswith(':256')}
out['space_out'] = {k: round(f(v), 4) for k, v in P.items() if k[0] in 'do' and k.endswith(':32')}   # only links that write a space (not inputs to unit 32)
# 3 units
units = []
for u in range(m.width):
    ins = sorted([(int(k.split(':')[1]), f(v)) for k, v in P.items() if k[0] == 'i' and int(k.split(':')[2]) == u], key=lambda x: -abs(x[1]))
    outs = sorted([(int(k.split(':')[2]), f(v)) for k, v in P.items() if k[0] == 'o' and int(k.split(':')[1]) == u], key=lambda x: -abs(x[1]))
    loop = P.get(f'r:{u}:{u}'); cross = [(k, round(f(v), 3)) for k, v in P.items() if k[0] == 'r' and k.split(':')[1] != k.split(':')[2] and (int(k.split(':')[1]) == u)]
    kind = 'copy relay' if len(ins) == 1 and len(outs) == 1 and ins[0][0] == outs[0][0] else 'lead-byte memory' if outs and outs[0][0] >= 0xC2 else 'other'
    units.append(dict(unit=u, kind=kind, fed=[(hexb(b), round(w, 3)) for b, w in ins[:3]], pushes=[(hexb(b), round(w, 3)) for b, w in outs[:2]],
                      loop=round(f(loop), 3) if loop is not None else None, cross=cross[:3]))
out['units'] = units
# 4 activity: how often each unit is strongly on over the taught lessons (latch check)
on = collections.Counter(); pos = 0
for _, q, a in rows:
    seq = list(q.encode()) + list(a.encode()) + [256]; h = {}
    for t in range(len(seq) - 1):
        h, z = m.tick(seq[t], h, E); pos += 1
        for u, v in h.items():
            if abs(v) >= .9: on[u] += 1
out['latch'] = {f'H{u}': round(on[u] / pos, 3) for u in range(m.width) if on[u]}
# 5 per group: bytes right, lead byte, last byte, own first byte, own whole char, stopped
groups = collections.defaultdict(list)
for r in rows: groups[r[0]].append(r)
res = {}
for g, part in groups.items():
    right = tot = lead = last = first = whole = stopped = 0
    for _, q, a in part:
        seq = list(q.encode()) + list(a.encode()) + [256]; p = len(q.encode()); h = {}
        for t in range(len(seq) - 1):
            h, z = m.tick(seq[t], h, E); gb = max(range(257), key=lambda k: z.get(k, 0.))
            if t >= p - 1:
                tot += 1; ok = gb == seq[t + 1]; right += ok
                if t == p - 1: lead += ok
                if t == len(seq) - 3: last += ok
        o = observe(m, q.encode(), 16); ab = a.encode()
        first += o.raw[:1] == ab[:1]; whole += o.raw[:len(ab)] == ab; stopped += o.terminated
    res[g] = dict(n=len(part), bytes_right=round(100 * right / tot, 1), lead=lead, last=last, own_first=first, own_whole=whole, stopped=stopped)
out['groups'] = res
# 6 one-byte copy coverage
one = sorted({r[1] for r in rows if len(r[1].encode()) == 1})
direct = [c for c in one if f'd:{ord(c)}:{ord(c)}' in P]; relay = [u['fed'][0][0] for u in units if u['kind'] == 'copy relay']
out['one_byte'] = dict(taught=len(one), direct_copy=len(direct), via_unit=len(relay), missing=''.join(c for c in one if c not in direct and c not in relay))
# 7 what it writes, a sample
samp = [rows[i] for i in range(0, len(rows), max(1, len(rows) // 8))]
out['writes'] = [(q, observe(m, q.encode(), 16).raw.decode('utf-8', 'replace').replace('\x00', '∅')[:10]) for _, q, _ in samp]
# 8 timeline from saves
tl = []
for s in range(0, step + 1, 25):
    try: mm = load(live, s)
    except Exception: continue
    lp = [round(f(v), 3) for k, v in mm.params.items() if k[0] == 'r' and k.split(':')[1] == k.split(':')[2]]
    tl.append((s, len(mm.params), mm.width, sum(k.endswith(':256') for k in mm.params), max(lp) if lp else None))
out['timeline'] = tl
if cmp_dir:
    c = load(cmp_dir, step); lp = [f(v) for k, v in c.params.items() if k[0] == 'r' and k.split(':')[1] == k.split(':')[2]]
    out['try1_same_save'] = dict(weights=len(c.params), units=c.width, stop=sum(k.endswith(':256') for k in c.params), max_loop=round(max(lp), 3))
print(json.dumps(out, ensure_ascii=False))
