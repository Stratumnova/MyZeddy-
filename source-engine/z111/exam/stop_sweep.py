"""Read-only stop sweep (Zed 2026-12-26). For every taught lesson: feed the right question and the right answer, then read
the model's next choice, where the stop should win. Grouped by answer style. Usage: python3 -I stop_sweep.py <save> [out.json]"""
import sys, json, math, collections
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(REPO / 'z111/engine'), str(REPO)]
import trainer_candidate as tc
from engine_candidate import CompletionBranch
step = int(sys.argv[1]); live = Path(tc.RUN['run_dir'])
m = tc.Trainer.load_neural(str(live / f'neural-{step:05d}.npz'))[0]; E = m.edges(); P = m.params
rows = json.loads((REPO / tc.RUN['curriculum_file']).read_text())[:step]
sets = tc.RUN['sets']
def set_of(i): return next((s['set'] for s in sets if s['start'] <= i <= s['end']), '?')
def name(b): return 'STOP' if b == 256 else ('SP' if b == 32 else chr(b) if 32 < b < 127 else '%02X' % b)
def cls(b): return 'punct . !' if b in (46, 33) else 'letter' if chr(b).isalpha() and b < 128 else 'digit' if 48 <= b <= 57 else 'mark < >' if b in (60, 62) else 'other 1-byte' if b < 128 else 'multi-byte'
def qstyle(kind, q):
    if ', ' in q: return 'name, start'
    if q.rstrip().endswith(('<', '>')): return 'mark at end'
    if ' ' in q: return 'spaced'
    return 'bare'
recs = []
for i, (kind, q, a) in enumerate(rows, 1):
    h = {}; z = {}
    for b in (q + a).encode(): h, z = m.tick(b, h, E)
    base, pr, _ = CompletionBranch.prob(z)
    ps = pr.get(256, base)
    ranked = sorted(range(257), key=lambda x: -z.get(x, 0.))
    top = ranked[0]; rank = ranked.index(256) + 1
    ab = a.encode(); last = ab[-1]
    recs.append(dict(lesson=i, set=set_of(i), kind=kind, q=q, a=a, p_stop=ps, rank=rank, top=top, top_is_copy=top == last,
                     gap=z.get(top, 0.) - z.get(256, 0.), last=last, last2=ab[-2:], alen=len(ab), qstyle=qstyle(kind, q)))
def group(key):
    g = collections.defaultdict(list)
    for r in recs: g[key(r)].append(r)
    out = []
    for k, v in g.items():
        tops = collections.Counter(name(r['top']) for r in v).most_common(3)
        out.append(dict(group=k, lessons=len(v), p_stop_mean=round(sum(r['p_stop'] for r in v) / len(v), 5),
                        p_stop_best=round(max(r['p_stop'] for r in v), 5), rank_median=sorted(r['rank'] for r in v)[len(v) // 2],
                        gap_mean=round(sum(r['gap'] for r in v) / len(v), 4), top_is_copy=f"{sum(r['top_is_copy'] for r in v)}/{len(v)}", top_choices=tops))
    return sorted(out, key=lambda x: -x['p_stop_mean'])
stop_links = {k: round(float(v[0]), 4) for k, v in P.items() if k.endswith(':256')}
copy_links = {k: round(float(v[0]), 4) for k, v in P.items() if k.startswith('d:') and k.split(':')[1] == k.split(':')[2]}
out = dict(save=step, lessons=len(recs), stop_top=sum(r['top'] == 256 for r in recs),
           by_last_byte_class=group(lambda r: cls(r['last'])), by_answer_length=group(lambda r: min(r['alen'], 5)),
           by_question_style=group(lambda r: r['qstyle']), by_set=group(lambda r: r['set']),
           by_last_two=group(lambda r: ''.join(name(b) for b in r['last2']))[:25],
           best_lessons=[dict(set=r['set'], q=r['q'], a=r['a'], p_stop=round(r['p_stop'], 5), rank=r['rank'], top=name(r['top']))
                         for r in sorted(recs, key=lambda r: -r['p_stop'])[:15]],
           stop_links=dict(sorted(stop_links.items(), key=lambda x: -abs(x[1]))), copy_links_punct={k: v for k, v in copy_links.items() if k in ('d:46:46', 'd:33:33')},
           copy_links_count=len(copy_links), uniform=round(1 / 257, 5))
if len(sys.argv) > 2: Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({k: out[k] for k in ('save', 'lessons', 'stop_top', 'uniform', 'stop_links', 'copy_links_punct', 'copy_links_count')}, ensure_ascii=False))
for k in ('by_last_byte_class', 'by_answer_length', 'by_question_style', 'by_set'):
    print('==', k)
    for g in out[k]: print(' ', g['group'], '| n', g['lessons'], '| p_stop', g['p_stop_mean'], 'best', g['p_stop_best'], '| rank', g['rank_median'], '| gap', g['gap_mean'], '| top=copy', g['top_is_copy'], '|', g['top_choices'])
print('== by_last_two (top 12)')
for g in out['by_last_two'][:12]: print(' ', repr(g['group']), '| n', g['lessons'], '| p_stop', g['p_stop_mean'], '| rank', g['rank_median'], '| top=copy', g['top_is_copy'], '|', g['top_choices'])
print('== best single lessons')
for r in out['best_lessons'][:10]: print(' ', r)
