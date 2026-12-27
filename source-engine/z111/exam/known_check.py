"""Known-character check (read-only). For each simple character: does the save give it back as the first byte when the
prompt is the character alone (memory on), when it is "eos <c>", and fully on its own with the stop?
Usage: python3 -I known_check.py <step> <out.json>"""
import sys, json
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'z111/engine'), str(REPO)]
import trainer_candidate as tc
from completion_candidate import observe
step = int(sys.argv[1]); out = Path(sys.argv[2])
m, _, _ = tc.Trainer.load_neural(Path(tc.RUN['run_dir']) / f'neural-{step:05d}.npz'); E = m.edges()
POOL = list('abcdefghijklmnopqrstuvwxyz') + list('ABCDEFGHIJKLMNOPQRSTUVWXYZ') + list('0123456789') + list('.,!?:;-+=') + list('éñüöäç°²½ß')
def first(p):
    h = {}; z = {}
    for b in p.encode(): h, z = m.tick(b, h, E)
    return max(range(257), key=lambda k: z.get(k, 0.))
res = {}
for c in POOL:
    t = c.encode()[0]; o = observe(m, c.encode(), 6)
    res[c] = dict(alone_on=first(c) == t, eos_on=first(f'eos {c}') == t, free_with_stop=o.raw == c.encode() and o.terminated)
summ = {k: sum(v[k] for v in res.values()) for k in ('alone_on', 'eos_on', 'free_with_stop')}
out.write_text(json.dumps(dict(step=step, pool=len(POOL), summary=summ, chars=res), ensure_ascii=False, indent=0))
print(json.dumps(dict(step=step, pool=len(POOL), **summ, weak_alone=''.join(c for c, v in res.items() if not v['alone_on'])), ensure_ascii=False))
