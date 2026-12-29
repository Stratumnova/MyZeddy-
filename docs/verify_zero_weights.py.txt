#!/usr/bin/env python3
"""Independent, disposable zero-weight and a-to-a growth verification.
Usage: python docs/verify_zero_weights.py /path/to/MyZeddy-/source-engine
Requires Python 3 and NumPy; never opens an owner checkpoint or trains a live model.
"""
import hashlib, json, math, sys, tempfile
from pathlib import Path
import numpy as np

source = Path(sys.argv[1]).resolve()
expected = {
    'raw_sparse_engine.py': '4eb26c85e44955033762dfb23a551ca14d7f07e6fb49681fe68c42414d710fe9',
    'raw_checkpoint.py': '4effc0254c150610af4da5a21009cdb961d7e49118c891babc1fbf1f807a5da7',
    'ab_resource.py': 'b83d0c4dae1ee5153e9607c46083ad903232b5fa43ac7e374fb139650eeb4353',
}
for name, digest in expected.items():
    assert hashlib.sha256((source/'src/core'/name).read_bytes()).hexdigest() == digest, name
sys.path.insert(0, str(source))
from src.core.raw_sparse_engine import ZeddyPureBranch, restore
from src.core.raw_checkpoint import GenericAdam, save_checkpoint

seq = [97, 97]  # prompt a, target a, raw byte-level base engine (no EOS)
m = ZeddyPureBranch(width=0, seed=52)
opt = GenericAdam(m.params)
rng = np.random.default_rng(52)
def snapshot(model, optimizer):
    loss, grads = model.loss_and_grad(seq, 1)
    return dict(weights=model.param_count(), width=model.width,
                attention_width=model.attention_width, optimizer_arrays=len(optimizer.m)+len(optimizer.v),
                loss=loss, logits=model.forward(seq)[0],
                edges={k:float(v[0]) for k,v in model.params.items()}, grad_keys=list(grads))
cold = snapshot(m,opt)
assert cold['weights']==cold['width']==cold['attention_width']==cold['optimizer_arrays']==0
assert cold['logits']==[{},{}] and cold['grad_keys']==[] and math.isclose(cold['loss'],math.log(256))
with tempfile.TemporaryDirectory() as d:
    cold_file=Path(d)/'cold.npz'
    save_checkpoint(cold_file,m,opt,rng,{'data_hash':'a-test'})
    with np.load(cold_file,allow_pickle=False) as z:
        assert z.files==['meta']
    cm,co,_,_=restore(cold_file,'a-test',600)
    assert snapshot(cm,co)==cold
    assert m.grow(seq,1,opt,rng,limit=2)==1
    one=snapshot(m,opt)
    assert set(one['edges'])=={'d:97:97'} and one['width']==0 and one['loss']<cold['loss']
    assert m.grow(seq,1,opt,rng,limit=2)==2
    three=snapshot(m,opt)
    assert set(three['edges'])=={'d:97:97','i:97:0','o:0:97'} and three['width']==1 and three['loss']<one['loss']
    assert three['optimizer_arrays']==6
    assert m.grow(seq,1,opt,rng,limit=2,ceiling=3)==0
    assert snapshot(m,opt)==three
    grown_file=Path(d)/'grown.npz'
    save_checkpoint(grown_file,m,opt,rng,{'data_hash':'a-test'})
    with np.load(grown_file,allow_pickle=False) as z:
        grown_members=sorted(z.files)
        assert len(grown_members)==10
    gm,go,_,_=restore(grown_file,'a-test',600)
    assert snapshot(gm,go)==three
    reject=ZeddyPureBranch(width=0);ro=GenericAdam(reject.params,lr=0)
    assert reject.grow(seq,1,ro,rng,limit=2)==0
    assert snapshot(reject,ro)==cold
print(json.dumps(dict(status='PASS', source_sha256=expected, cold=cold, after_direct=one,
    after_hidden_pair=three, rejected_zero_lr_preserves_cold=True, ceiling_preserves_three=True,
    cold_archive_members=['meta'], grown_archive_members=grown_members, exact_restore=True),indent=2))
