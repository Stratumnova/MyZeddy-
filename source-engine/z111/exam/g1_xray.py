"""Grade 1 lesson X-ray (read-only). For a save, looks at lessons already taught (a fixed sample) and shows what the
model does after the question: its top first byte, how many answer bytes are right when it is shown the right bytes
before them, the stop, and what it says on its own.
Usage: python3 -I g1_xray.py <step> [sample size] [run folder]"""
import sys, json, random, collections
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "z111/engine"), str(REPO)]
import trainer_candidate as tc
from completion_candidate import observe
step = int(sys.argv[1]); n = int(sys.argv[2]) if len(sys.argv) > 2 else 80
root = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(tc.RUN["run_dir"])
rows = json.loads((REPO / tc.RUN["curriculum_file"]).read_text())
upto = max(step, 25)
sample = random.Random(7).sample(range(1, max(26, step) + 1), min(n, max(25, step)))  # lessons taught so far, fixed seed
m, _, _ = tc.Trainer.load_neural(root / f"neural-{step:05d}.npz"); E = m.edges()
def show(b): return chr(b) if 32 <= b < 127 else ("<stop>" if b == 256 else f"<{b}>")
tot = collections.Counter(); firsts = collections.Counter(); says = collections.Counter(); ex = []
by = collections.defaultdict(lambda: [0, 0, 0])
for i in sample:
    skill, q, a = rows[i - 1]; subj = skill.split("-")[1]
    t = list(a.encode()) + [256]; h = {}; z = {}
    for b in q.encode(): h, z = m.tick(b, h, E)
    top = max(range(257), key=lambda k: z.get(k, 0.)); firsts[show(top)] += 1
    ok = []
    for j, b in enumerate(t):
        ok.append(max(range(257), key=lambda k: z.get(k, 0.)) == b)
        if j < len(t) - 1: h, z = m.tick(b, h, E)
    o = observe(m, q.encode(), 16); said = o.raw.decode("utf-8", "replace")
    says[said[:8]] += 1
    tot["bytes"] += len(t) - 1; tot["bytes_right"] += sum(ok[:-1]); tot["stop_right"] += ok[-1]; tot["first_right"] += ok[0]
    tot["whole_forced"] += all(ok); tot["free_right"] += o.raw == a.encode() and o.terminated; tot["n"] += 1
    by[subj][0] += 1; by[subj][1] += ok[0]; by[subj][2] += sum(ok[:-1]) / max(1, len(t) - 1)
    if len(ex) < 8: ex.append((q[-40:], a, said))
print(f"save {step}: weights {len(m.params)}, memory {sum(1 for k in m.params if k[0] == 'r')}, taught-lesson sample {tot['n']}")
print(f"  answer bytes right with help {tot['bytes_right']}/{tot['bytes']} | first byte {tot['first_right']}/{tot['n']} | stop {tot['stop_right']}/{tot['n']} | whole answer with help {tot['whole_forced']} | free right {tot['free_right']}")
print("  by subject (n, first byte right, avg share of bytes right):", {s: (v[0], v[1], round(v[2] / v[0], 2)) for s, v in by.items()})
print("  its top first byte after a question:", firsts.most_common(6))
print("  what it says on its own (first 8 chars):", says.most_common(5))
for q, a, s in ex[:5]: print(f"    ...{q!r} want {a!r} said {s!r}")

# Shortcut split (Zed 2026-12-24): is it finding the target, or using the last byte?
# Group A: the answer's first byte is the prompt's last byte (finding the target and the last-byte habit look the same).
# Group B: it is not (only real work can score). Each group is scored with memory on and with memory off.
def split(model_edges):
    g = {'A last byte': [0, 0], 'B elsewhere': [0, 0]}
    for i in sample:
        skill, q, a = rows[i - 1]; qb = q.encode(); t = a.encode()[0]
        key = 'A last byte' if qb[-1] == t else 'B elsewhere'
        h = {}; z = {}
        for b in qb: h, z = m.tick(b, h, model_edges)
        g[key][0] += max(range(257), key=lambda k: z.get(k, 0.)) == t; g[key][1] += 1
    return {k: f'{v[0]}/{v[1]}' for k, v in g.items()}
print('  shortcut split, first byte right (memory on):', split(E))
_r = {k: m.params.pop(k) for k in [k for k in m.params if k[0] == 'r']}
try: print('  shortcut split, first byte right (memory off):', split(m.edges()))
finally: m.params.update(_r)
