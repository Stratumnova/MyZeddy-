"""Cumulative context retention for this repo's run (read-only report; Zed 2026-12-25). Reads sleep-xray.jsonl, changes nothing.
Per accepted Sleep structure: context before/after, that Sleep's drop, the running product of retention, and lessons whose
memory help was lost and has not come back. Usage: python3 -I context_retention.py [run_dir]"""
import json, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
RUN = json.loads((REPO / 'z111/engine/r12-run.json').read_text())   # Batch 04: this repo's run, from its run file
SEED = json.loads((REPO / 'z111/engine/z111-settings.json').read_text()).get('seed')
run = Path(sys.argv[1] if len(sys.argv) > 1 else RUN['run_dir'])
cycle, step, rows, lost_now, ever = 0, None, [], set(), set()
cum = 1.0
for line in open(run / 'sleep-xray.jsonl'):
    e = json.loads(line)
    if e.get('event') == 'cycle_start':
        cycle += 1; step = e.get('step', e.get('lesson', cycle * 100))
    if e.get('event') != 'structural_decision' or not e['result'].get('accepted'):
        continue
    r = e['result']; lo = set(r.get('context_lost_ids', [])); ga = set(r.get('context_gained_ids', []))
    after = r['context']; before = after - len(ga) + len(lo)
    keep = (before - len(lo)) / before if before else 1.0   # share of lessons that had memory help and kept it
    cum *= keep
    lost_now = (lost_now | lo) - ga; ever |= ga
    rows.append((step, r['level'], before, after, len(lo), len(ga), 100 * (1 - keep), 100 * cum, len(lost_now)))
out = [f"# {RUN['run_id']} context retention, seed {SEED} (read-only report)", '',
       'Per accepted Sleep structure. "Drop" = share of lessons that had memory help before this Sleep and lost it. '
       '"Kept so far" multiplies those, so it shows the compounding Zed\'s 13% per-Sleep allowance can add up to. '
       '"Still lost" = lessons that lost memory help at some Sleep and have not regained it.', '',
       '| Sleep | level | context before | after | lost | gained | drop % | kept so far % | still lost |', '|---|---|---|---|---|---|---|---|---|']
out += ['| %s | %d | %d | %d | %d | %d | %.1f | %.1f | %d |' % x for x in rows]
out += ['', 'Lessons that ever had memory help: %d. Lost and not back now: %s' % (len(ever), sorted(lost_now) or 'none')]
dst = run / 'context-retention.md'; dst.write_text('\n'.join(out) + '\n'); print('\n'.join(out[4:]))
