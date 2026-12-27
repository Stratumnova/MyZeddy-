"""Which characters of Zed's full list (428) has picked up, read-only on a save.
For each character alone as the prompt (a bare copy, never taught in that form):
  first     the first byte of its answer is right (free running)
  bytes     every byte of the character is right when given the right bytes before it (forced)
  full      it writes the whole character by itself (free running)
  clean     ... and then stops
A character is "picked up" when bytes is right; "on the way" when only the first byte is right; otherwise "not yet".
Usage: python3 -I z111/exam/char_pickup.py <step>   -> records/sets/char-pickup-<step>.json / .md"""
import sys, json
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'z111/engine'), str(REPO)]
import trainer_candidate as tc
from completion_candidate import observe
step = int(sys.argv[1]); root = Path(tc.RUN['run_dir'])
m, _, meta = tc.Trainer.load_neural(root / f'neural-{step:05d}.npz'); E = m.edges()
full = json.loads((REPO / 'z111/curriculum/reference/full-character-list.json').read_text())
taught = set(''.join(r[2] for r in json.loads((REPO / tc.RUN['curriculum_file']).read_text())[:step]).replace(' ', ''))
def forced(c):
    a = list(c.encode()); h = {}; z = {}
    for b in a: h, z = m.tick(b, h, E)          # the prompt: the character itself
    ok = []
    for i, t in enumerate(a + [256]):
        ok.append(max(range(257), key=lambda k: z.get(k, 0.)) == t)
        if i < len(a): h, z = m.tick(t, h, E)
    return ok
rows = {}
for n, chars in full.items():
    for c in chars:
        if c == ' ': continue
        f = forced(c); o = observe(m, c.encode(), len(c.encode()) + 6); w = c.encode()
        rows[c] = dict(bytes_len=int(n), taught=c in taught, first=len(o.raw) > 0 and o.raw[0] == w[0], bytes=all(f[:-1]),
                       full=o.raw[:len(w)] == w, clean=o.raw == w and o.terminated, stop_forced=f[-1])
status = lambda r: 'picked up' if r['bytes'] else 'on the way' if r['first'] else 'not yet'
summary = {}
for c, r in rows.items():
    s = summary.setdefault(f'{r["bytes_len"]}-byte', {'picked up': [], 'on the way': [], 'not yet': []}); s[status(r)].append(c)
out = REPO / 'records/sets'; out.mkdir(parents=True, exist_ok=True)
(out / f'char-pickup-{step:05d}.json').write_text(json.dumps(dict(step=step, weights=len(m.params), rows=rows), ensure_ascii=False, indent=0))
md = [f'# Characters picked up at lesson {step} ({len(m.params)} weights)', '', '| Size | Picked up | On the way | Not yet |', '|---|---|---|---|']
for k in sorted(summary): md.append(f'| {k} | {len(summary[k]["picked up"])} | {len(summary[k]["on the way"])} | {len(summary[k]["not yet"])} |')
tot = {s: sum(len(v[s]) for v in summary.values()) for s in ('picked up', 'on the way', 'not yet')}
md += [f'| all | {tot["picked up"]} | {tot["on the way"]} | {tot["not yet"]} |', '']
md += [f'free whole character: {sum(r["full"] for r in rows.values())}, and stopped: {sum(r["clean"] for r in rows.values())}', '']
for k in sorted(summary):
    for s in ('picked up', 'on the way', 'not yet'): md.append(f'**{k} {s}:** ' + (' '.join(summary[k][s]) or '-'))
    md.append('')
(out / f'char-pickup-{step:05d}.md').write_text('\n'.join(md)); print('\n'.join(md))
