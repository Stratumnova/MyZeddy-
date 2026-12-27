"""Owner surgery (set_weight) at a committed boundary: only the named weight changes, once, with scope checks."""
import json, tempfile, hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from owner_pause_candidate import boundary_surgery

def fixture():
    d = Path(tempfile.mkdtemp()) / 'zeddyzero'; d.mkdir()
    f = d / 'neural-00400.npz'; f.write_bytes(b'fixture checkpoint bytes')
    params = {'i:115:13': np.array([11.366472]), 'r:13:13': np.array([1.146]), 'd:97:97': np.array([0.2])}
    opt = SimpleNamespace(m={k: np.array([0.001]) for k in params}, v={k: np.array([1e-6]) for k in params})
    t = SimpleNamespace(model=SimpleNamespace(params=params), opt=opt, meta={'step': 400})
    dec = dict(operator='Zed', action='set_weight', run_id='zeddyzero', step=400,
               checkpoint_sha256=hashlib.sha256(f.read_bytes()).hexdigest(), key='i:115:13', value=2.366472)
    return t, d, dec

t, d, dec = fixture()
before = {k: float(v[0]) for k, v in t.model.params.items()}; m0 = dict(t.opt.m); v0 = dict(t.opt.v)
r = boundary_surgery(t, d, dict(dec))
assert r == dict(key='i:115:13', step=400, before=11.366472, after=2.366472), r
assert float(t.model.params['i:115:13'][0]) == 2.366472
for k in before:
    if k != 'i:115:13': assert float(t.model.params[k][0]) == before[k]
assert t.opt.m == m0 and t.opt.v == v0                        # optimizer memory untouched
assert boundary_surgery(t, d, dict(dec)) is False             # applied once only
assert len(t.meta['owner_surgery']) == 1 and t.meta['owner_surgery_results'][0]['before'] == 11.366472

for bad in (dict(dec, step=375), dict(dec, checkpoint_sha256='0' * 64), dict(dec, operator='GPT'),
            dict(dec, key='i:999:13'), dict(dec, value=float('nan')), dict(dec, value=True), dict(dec, extra=1)):
    t2, d2, _ = fixture()
    bad = dict(bad); bad.setdefault('checkpoint_sha256', dec['checkpoint_sha256'])
    try:
        boundary_surgery(t2, d2, bad); raise AssertionError(f'accepted bad decision {bad}')
    except ValueError:
        assert float(t2.model.params['i:115:13'][0]) == 11.366472
t3, d3, dec3 = fixture(); t3.meta['step'] = 410
try: boundary_surgery(t3, d3, dict(dec3, step=410)); raise AssertionError('off-boundary accepted')
except ValueError: pass
print('boundary surgery: PASS')
