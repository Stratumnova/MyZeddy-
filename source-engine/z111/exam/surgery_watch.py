"""Surgery watch (read-only): tracks one weight after owner surgery (Zed, 2026-12-25: i:115:13, 's' -> H13).
For a save it records:
  strength   the weight's value and its Adam moments (m, v)
  activation H13's value at the end of each taught prompt and on the probe set (mean, share above 0.9)
  gradient   d(loss)/d(weight) averaged over all taught lessons and over the last 25 (same loss the trainer uses)
  reward     the run's reward balance/debt and multipliers as stored in the save
  accuracy   copy probes (copy:/repeat:/bare, 94 one-byte + 63 two-byte characters): first byte, full char, stop;
             plus the 's' character itself and the taught-lesson first byte
Usage: python3 -I surgery_watch.py <checkpoint.npz> <out.jsonl> [weight key]   (appends one line)
Runs from a scratch copy of the engine so the run's own lock is never touched."""
import sys, json, shutil, tempfile, math
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
ckpt, out = Path(sys.argv[1]), Path(sys.argv[2]); KEY = sys.argv[3] if len(sys.argv) > 3 else 'i:115:13'
import numpy as np
with np.load(ckpt, allow_pickle=False) as z:
    raw = json.loads(str(z['meta'].item())); ident = raw['data_hash']
tmp = Path(tempfile.mkdtemp(prefix='zz-surgwatch-', dir=str(REPO.parent)))
try:
    shutil.copytree(REPO / 'z111/engine', tmp / 'z111/engine'); shutil.copytree(REPO / 'src', tmp / 'src')
    run = json.loads((tmp / 'z111/engine/r12-run.json').read_text()); run['curriculum_sha256'] = ident; run['lineage'] = []
    (tmp / 'z111/engine/r12-run.json').write_text(json.dumps(run))
    sys.path[:0] = [str(tmp / 'z111/engine'), str(tmp)]
    import trainer_candidate as tc
    from completion_candidate import training_targets
    m, o, meta = tc.Trainer.load_neural(ckpt); E = m.edges()
    unit = int(KEY.split(':')[2]) if KEY[0] in 'ir' else int(KEY.split(':')[1])
    w = float(m.params[KEY][0]) if KEY in m.params else None
    row = dict(save=ckpt.name, step=meta.get('absolute_lesson_step', meta['step']), weights=len(m.params), key=KEY,
               strength=w, adam_m=float(o.m[KEY][0]) if KEY in o.m else None, adam_v=float(o.v[KEY][0]) if KEY in o.v else None)
    # taught lessons, in order
    pres = sorted(meta['presented'], key=lambda r: r[0])
    seqs = [(list(bytes.fromhex(q)) + list(training_targets(bytes.fromhex(a))), len(bytes.fromhex(q)), bytes.fromhex(a)) for _, q, a, _ in pres]
    def end_state(prompt):
        h = {}; z = {}
        for b in prompt: h, z = m.tick(b, h, E)
        return h, z
    acts = []; firsts = 0; grads = []
    for s, p, a in seqs:
        h, z = end_state(s[:p]); acts.append(h.get(unit, 0.0))
        firsts += max(range(257), key=lambda k: z.get(k, 0.)) == a[0]
        _, g = m.loss_and_grad(s, p)[:2]
        grads.append(float(g.get(KEY, 0.0)) if isinstance(g, dict) else 0.0)
    row['activation_taught'] = dict(mean=float(np.mean(acts)) if acts else 0.0, share_above_0_9=float(np.mean([abs(x) > .9 for x in acts])) if acts else 0.0)
    row['gradient'] = dict(mean_all=float(np.mean(grads)) if grads else 0.0, mean_abs_all=float(np.mean(np.abs(grads))) if grads else 0.0,
                           mean_abs_last25=float(np.mean(np.abs(grads[-25:]))) if grads else 0.0, lessons=len(grads))
    row['taught_first_byte'] = f'{firsts}/{len(seqs)}'
    # probes
    ch = json.loads((REPO / 'z111/curriculum/chars.json').read_text())
    def answer(prompt, n=8):
        h, z = end_state(prompt); outb = []
        for _ in range(n):
            b = max(range(257), key=lambda k: z.get(k, 0.))
            if b == 256: return bytes(outb), True, h
            outb.append(b); h, z = m.tick(b, h, E)
        return bytes(outb), False, h
    acc = {}; pact = []
    for g in ('one', 'two'):
        fb = full = stop = 0; n = 0
        for c in ch[g]:
            for tpl in ('copy: {}', 'repeat: {}', '{}'):
                a, st, _ = answer(tpl.format(c).encode()); cb = c.encode(); n += 1
                fb += a[:1] == cb[:1]; full += a[:len(cb)] == cb; stop += st and a == cb
                pact.append(end_state(tpl.format(c).encode())[0].get(unit, 0.0))
        acc[g] = dict(first_byte=f'{fb}/{n}', full_char=f'{full}/{n}', clean_stop=f'{stop}/{n}')
    s_res = {tpl: answer(tpl.encode())[0][:4].hex() for tpl in ('s', 'copy: s', 'repeat: s', 'eos s')}
    row['probe_accuracy'] = acc; row['s_answers_hex'] = s_res
    row['activation_probes'] = dict(mean=float(np.mean(pact)), share_above_0_9=float(np.mean([abs(x) > .9 for x in pact])))
    rep = meta.get('mailbox_report', {})
    row['reward'] = {k: rep.get(k) for k in ('reward_positive', 'reward_debt', 'reward_lessons', 'complete', 'runaway', 'collapse')}
    row['sleep_cycles'] = meta.get('sleep_cycles'); row['owner_surgery'] = meta.get('owner_surgery')
    # GPT runaway audit list + the 16 memory self-loops (born big by design at R15 Sleep 100; tracked, not touched)
    WATCH = ['r:13:2', 'r:13:9', 'r:13:11', 'o:11:93', 'o:5:74', 'r:13:5', 'd:240:159'] + [f'r:{k}:{k}' for k in range(16)]
    row['watch'] = {k: (float(m.params[k][0]) if k in m.params else None) for k in WATCH}
    with open(out, 'a') as f: f.write(json.dumps(row) + '\n')
    print(json.dumps(row, indent=1))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
