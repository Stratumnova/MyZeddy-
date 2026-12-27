"""Read-only Sleep diagnostics (Zeddybase Batch 02, B01). Teacher-forced byte positions for chosen lessons: for every answer
byte and the stop (EOS, its own position), is it the model's top choice when given the right bytes before it? Uses only the
model's pure forward step (tick over its edges). It never trains, never calls loss/gradient code, never touches parameters,
optimizer moments, saturation counters or reward. These positions are diagnostics, separate from the autonomous retention
(exact answer + learned stop) that Sleep decisions use."""
COMPLETE = 256


def positions(model, question, answer, edges=None):
    """List of True/False per target position (answer bytes, then EOS)."""
    e = model.edges() if edges is None else edges
    targets = list(answer) + [COMPLETE]; h = {}; z = {}
    for b in question: h, z = model.tick(b, h, e)
    out = []
    for i, t in enumerate(targets):
        top = max(range(257), key=lambda k: z.get(k, 0.))
        out.append(top == t)
        if i < len(targets) - 1: h, z = model.tick(t, h, e)
    return out


def report(before, after, items, lesson_ids, limit=None):
    """Per lesson (every one unless `limit` is given, for display only): right/wrong positions before and after, and the
    positions lost and gained."""
    eb, ea = before.edges(), after.edges(); out = {}
    for k in sorted(lesson_ids)[:limit]:
        q, a, _ = items[k]
        pb, pa = positions(before, q, a, eb), positions(after, q, a, ea)
        out[str(k)] = dict(before=''.join('1' if x else '0' for x in pb), after=''.join('1' if x else '0' for x in pa),
                           lost=[i for i, (x, y) in enumerate(zip(pb, pa)) if x and not y],
                           gained=[i for i, (x, y) in enumerate(zip(pb, pa)) if y and not x], eos_position=len(pb) - 1)
    return dict(kind='teacher-forced positions (diagnostic; decisions use autonomous exact answer + stop)', lessons=out,
                shown=len(out), total=len(lesson_ids))
