"""Sleep review (Zed 2026-12-25), read-only: every Sleep of this repo's run (r12-run.json), from its own launch log.
For each Sleep: the ordinary phase (kept or rolled back, and why) and every structural (memory) trial: what it added, what
it would have changed against the baseline, and which acceptance test failed.
Structural keep rule (structural_candidate.py): recurrent gain > 0, no right answer lost, loss not worse, context not lower,
context margin not lower, and (margin better or more right answers).
Usage: python3 -I z111/exam/sleep_review.py  -> records/xray/sleep-review.json / .md"""
import json
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
RUN = json.loads((REPO / 'z111/engine/r12-run.json').read_text())   # Batch 04 (S3): this run only, never another line's logs
_rd = Path(RUN['run_dir'])
LOGS = {RUN['run_id']: _rd.parent / (_rd.name + '.launch.log')}
def sleeps(path):
    seen = {}
    for line in open(path):
        if not line.startswith('{'): continue
        try: d = json.loads(line)
        except Exception: continue
        for s in d.get('last_sleep') or []:
            if s.get('step') == d['step']: seen[s['step']] = s
    return [seen[k] for k in sorted(seen)]
def failed(base, a):
    # base = [correct, loss, margin, context, use]; trial values from the attempt record
    out = []
    if not a.get('recurrent_gain', 0) > 1e-8: out.append('recurrent gain not positive')
    if a.get('lost_ids'): out.append(f"lost {len(a['lost_ids'])} right answers")
    if a['loss'] > base[1] + 1e-10: out.append('loss worse')
    if a['context'] < base[3]: out.append('context lower')
    if a['context_margin'] < base[4] - 1e-10: out.append('margin lower')
    return out or ['(kept)']
res = {}; md = ['# Sleep review: what every Sleep tried, kept and rejected', '']
for run, path in LOGS.items():
    rows = []
    if not path.exists():
        md += [f'## {run}', '', f'No launch log yet ({path.name}): this run has not started, so it has no Sleeps. Nothing from any other run is read.', '']
        res[run] = []; continue
    md += [f'## {run}', '', '| Sleep | Ordinary | added | local loss | retention | Memory trials (level: added, loss vs base, why rejected) |', '|---|---|---|---|---|---|']
    for s in sleeps(path):
        o = s.get('ordinary') or {}; st = s.get('structural') or {}; base = st.get('baseline') or [0, 0, 0, 0, 0]
        trials = []
        for a in st.get('attempts') or []:
            trials.append(dict(level=a['level'], accepted=a['accepted'], added=a['added'], loss=a['loss'], loss_change=round(a['loss'] - base[1], 4),
                               context=a['context'], base_context=base[3], margin=round(a['context_margin'], 3), base_margin=round(base[4], 3) if len(base) > 4 else None,
                               recurrent_gain=round(a.get('recurrent_gain', 0), 3), right=a['correct'], base_right=base[0], why=failed(base, a)))
        okeep = o.get('accepted')
        why_o = '' if okeep else ('retention worse' if o.get('retention_after', 0) > o.get('retention_before', 0) else 'local loss not better' if o.get('local_after', 0) >= o.get('local_before', 0) else 'behaviour')
        rows.append(dict(step=s['step'], accepted=s.get('accepted'), ordinary_kept=okeep, ordinary_reason=why_o, ordinary_added=o.get('added', []),
                         local=[o.get('local_before'), o.get('local_after')], retention=[o.get('retention_before'), o.get('retention_after')],
                         structural_kept=st.get('accepted'), structural_added=len(st.get('added') or []), trials=trials))
        t = '; '.join(f"L{x['level']}: +{x['added']}, {x['loss_change']:+.3f}, {'KEPT' if x['accepted'] else ', '.join(x['why'])}" for x in trials)
        lb, la = o.get('local_before'), o.get('local_after'); rb, ra = o.get('retention_before'), o.get('retention_after')
        md.append(f"| {s['step']} | {'kept' if okeep else 'rolled back: ' + why_o} | {len(o.get('added', []))} | {lb and round(lb, 3)} → {la and round(la, 3)} | {rb and round(rb, 4)} → {ra and round(ra, 4)} | {t} |")
    res[run] = rows; md.append('')
o = REPO / 'records/xray'; o.mkdir(parents=True, exist_ok=True)
(o / 'sleep-review.json').write_text(json.dumps(res, ensure_ascii=False, indent=1)); (o / 'sleep-review.md').write_text('\n'.join(md) + '\n')
print('\n'.join(md))
