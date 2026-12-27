"""Use-rule prune (owner order, Zed 2026-12-24). Applied only at a committed boundary
through owner-boundary-prune.json with "method": "use_rule".

A weight is removed only if no presented lesson loses a right answer byte (teacher-forced,
EOS included) and the total loss over presented lessons rises by at most 0.5%.
Zeddybase Batch 02: C04 "loses a right answer byte" is checked POSITION by position (a removal that keeps the count but
moves a right byte to another position is refused; gained positions then count as kept for later removals); C03 newborn-
protected weights (two accepted Sleeps after birth) are never removed, like frozen ones.
Batch 02 remediation (B2-R1): the hidden units active in each lesson are recomputed after every accepted removal (a removal
can wake a unit whose input was cancelled out, and later removals must be checked against that); at the end every lesson is
scored again from scratch and must keep every right position and match the claimed loss, or the whole prune is undone.
Candidates are tried smallest |weight| first. Same rule as the prune-vs-+50 test
(research-tmp/prunetest), where it cut R14 at 350 from 500 to 226 weights with no exam loss.
"""
import math

TOL = 0.005

def _ev(m, edges, s, p):
    h = {}; z = {}
    for b in s[:p]: h, z = m.tick(b, h, edges)
    tg = s[p:]; loss = 0.; cor = 0; right = set()
    for i, t in enumerate(tg):
        mx = max([0.] + list(z.values()))
        lse = mx + math.log(sum(math.exp(v - mx) for v in z.values()) + (257 - len(z)) * math.exp(-mx))
        loss += lse - z.get(t, 0.)
        k = max(range(257), key=lambda k: z.get(k, 0.)); cor += int(k == t)
        if k == t: right.add(i)
        if i < len(tg) - 1: h, z = m.tick(t, h, edges)
    return loss / len(tg), cor, frozenset(right)

def _active(m, edges, s):
    seen = set(); h = {}
    for b in s[:-1]:
        h, _ = m.tick(b, h, edges); seen.update(k for k, v in h.items() if v != 0.)
    return seen

def use_prune(m, o, seqs, frozen=(), tol=TOL, protected=frozenset()):
    """Mutates m.params and o.m / o.v. Returns a report."""
    edges = m.edges()
    order = (list(m.params), list(o.m), list(o.v))   # Batch 03: a refused prune restores the original order as well
    base = [_ev(m, edges, s, p) for s, p in seqs]
    fed = [set(s[:-1]) for s, p in seqs]
    act = [_active(m, edges, s) for s, p in seqs]
    L0 = sum(x[0] for x in base); budget = L0 * tol; spent = 0.; first = list(base); undo = []
    def affected(key):
        kind, a, _ = key.split(':'); a = int(a)
        if kind in ('d', 'i'): return [n for n, f in enumerate(fed) if a in f]
        return [n for n, u in enumerate(act) if a in u]
    removed = []
    for key in sorted(m.params, key=lambda k: abs(float(m.params[k][0]))):
        if key in frozen or key in protected: continue
        v = m.params.pop(key); e = m.edges(); ok = True; dl = 0.; new = {}
        for n in affected(key):
            s, p = seqs[n]; r = _ev(m, e, s, p)
            if not base[n][2] <= r[2]: ok = False; break   # C04: every right position must stay right
            new[n] = r; dl += r[0] - base[n][0]
        if ok and spent + dl <= budget:
            spent += dl; removed.append(key)
            for n, r in new.items(): base[n] = r
            undo.append((key, v, o.m.pop(key, None), o.v.pop(key, None)))
            act = [_active(m, e, s) for s, p in seqs]   # B2-R1: activity after this removal, for every lesson
        else:
            m.params[key] = v
    e = m.edges(); final = [_ev(m, e, s, p) for s, p in seqs]   # B2-R1: full fresh check, fail closed
    lost = [n for n, (a, b) in enumerate(zip(first, final)) if not a[2] <= b[2]]
    real = sum(x[0] for x in final); claimed = L0 + spent
    if lost or abs(real - claimed) > 1e-9 * max(1., abs(L0)) or real - L0 > budget + 1e-12:
        for key, v, om, ov in reversed(undo):
            m.params[key] = v
            if om is not None: o.m[key] = om
            if ov is not None: o.v[key] = ov
        for dct, keys in zip((m.params, o.m, o.v), order):   # same dict objects (the optimizer shares m.params), original order
            items = [(k, dct[k]) for k in keys if k in dct]; dct.clear(); dct.update(items)
        raise RuntimeError(f'use-rule prune refused and undone: the full final check disagrees with the step-by-step check '
                           f'({len(lost)} lesson(s) lose a right position; loss {real:.9f} vs claimed {claimed:.9f}); nothing was removed')
    return dict(method='use_rule', removed=removed, pruned=len(removed), weights_after=len(m.params),
                mean_loss_before=L0 / len(seqs), mean_loss_after=(L0 + spent) / len(seqs), tol=tol)
