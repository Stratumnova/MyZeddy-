"""Read-only (Zed 2026-12-26): for every taught question, the model's own free answer at one save, and how many of the
answer's first characters are right before it runs away. Usage: python3 -I two_char_check.py <save> [out.json]"""
import sys, json, collections
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(REPO / 'z111/engine'), str(REPO)]
import trainer_candidate as tc
from completion_candidate import observe
step = int(sys.argv[1]); live = Path(tc.RUN['run_dir'])
m = tc.Trainer.load_neural(str(live / f'neural-{step:05d}.npz'))[0]
rows = json.loads((REPO / tc.RUN['curriculum_file']).read_text())[:step]
sets = tc.RUN['sets']
def set_of(i): return next((s['set'] for s in sets if s['start'] <= i <= s['end']), '?')
per = collections.defaultdict(lambda: collections.Counter()); hits = []
for i, (kind, q, a) in enumerate(rows, 1):
    o = observe(m, q.encode(), 16)
    got = o.raw.decode('utf-8', 'replace')
    n = 0
    for x, y in zip(got, a):
        if x != y: break
        n += 1
    whole = got.startswith(a); stopped = whole and len(o.raw) == len(a.encode()) and not o.runaway if hasattr(o, 'runaway') else False
    s = set_of(i); per[s]['lessons'] += 1
    per[s]['first char right'] += n >= 1
    if len(a) >= 2: per[s]['answers of 2+ chars'] += 1; per[s]['first 2 chars right'] += n >= 2
    per[s]['whole answer right (then runs on)'] += whole
    if n >= 2 or (len(a) == 1 and n == 1):
        hits.append(dict(lesson=i, set=s, kind=kind, question=q, answer=a, wrote=got[:12], right_chars=n))
out = dict(save=step, per_set={k: dict(v) for k, v in per.items()}, right_first_two=[h for h in hits if len(h['answer']) >= 2],
           right_one_char_answers=[h for h in hits if len(h['answer']) == 1])
if len(sys.argv) > 2: Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1))
for k, v in out['per_set'].items(): print(k, v)
print('2+ char answers with the first two right:', len(out['right_first_two']))
for h in out['right_first_two'][:40]: print(f"  {h['set']:>5} {h['question']!r:>14} -> want {h['answer']!r:<8} wrote {h['wrote']!r}")
print('one-char answers right (then runs on):', len(out['right_one_char_answers']))
