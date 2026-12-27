"""Micro-pack mastery gate (Zed, 2026-12-24), read-only. Reads the sealed-exam result the watcher wrote at a lesson
(exam-g1-<step>.json) for the current micro pack and says whether the knowns are mastered.
Gate: knowns right first byte >= 90% now; once the stop starts working (any known with a clean stop), knowns right with
a clean stop >= 90%. Passed -> new weak characters may come in (and 200-lesson packs once the 100s are mastered).
Not passed -> the same weak set comes back in fresh wordings. Zed makes the call.
Usage: python3 -I micro_gate.py <step>"""
import sys, json
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'z111/engine'), str(REPO)]
cfg = json.loads((REPO / 'z111/engine/r12-run.json').read_text())
step = int(sys.argv[1]); run = Path(cfg['run_dir'])
doc = json.loads((run.parent / (run.name + '-exam') / f'exam-g1-{step:05d}.json').read_text())
tot = {}
for pk, subj in doc['packets'].items():
    for s, v in subj.items():
        k = s.split('-')[0]
        t = tot.setdefault(k, dict(n=0, free=0, first=0, stop=0)); [t.__setitem__(x, t[x] + v[x]) for x in ('n', 'free', 'first', 'stop')]
        print(f'{pk} {s}: free {v["free"]}/{v["n"]} | first byte {v["first"]}/{v["n"]} | stop {v["stop"]}/{v["n"]}')
kn = tot.get('known', dict(n=0, free=0, first=0, stop=0))
stop_working = kn['free'] > 0
rate = (kn['free'] if stop_working else kn['first']) / max(1, kn['n'])
need = 'knowns right with a clean stop' if stop_working else 'knowns right first byte'
print(f'GATE at {step}: {need} {rate:.0%} (pass line 90%) -> {"PASSED" if rate >= .9 else "not yet"}')
