import numpy as np, math, json, hashlib, io, sys
# Arithmetic only; no model, optimizer step, lessons, or training.
x=np.array([-12.,-1.123456789,-.500001,-.01,0.,.01,.500001,1.123456789,12.],dtype=np.float64)
y=np.array([.000000123,-.003,1.2,-5.1,0.,2.5,-2.3,9.1,1.],dtype=np.float64)
def record(v):
    a=np.asarray(v);return {'dtype':str(a.dtype),'shape':list(a.shape),'hex':a.tobytes().hex()}
out={}
for name,v in {
 'exp':np.exp(x),'log':np.log(np.abs(x)+.001),'tanh':np.tanh(x),'sum':np.sum(x),'mean':np.mean(y),'dot':np.dot(x,y),
 'norm':np.linalg.norm(x),'clip':np.clip(x,-.5,.5),'minimum':np.minimum(x,y),'where':np.where(x>0,x,y),'sqrt':np.sqrt(np.abs(y)),
 'scalar_math_exp':np.array([math.exp(float(v)) for v in x]),'scalar_math_tanh':np.array([math.tanh(float(v)) for v in x]),
 'scalar_math_log':np.array([math.log(abs(float(v))+.001) for v in x]),
 'adam_arithmetic':(.9*x+.1*y)/(np.sqrt(.999*x*x+.001*y*y)+1e-8),
 'rng':np.random.default_rng(0).integers(0,2**32,32,dtype=np.uint32)
}.items():out[name]=record(v)
buf=io.BytesIO();np.savez(buf,x=x,y=y,meta=json.dumps({'seed':0,'step':0}));buf.seek(0)
with np.load(buf,allow_pickle=False) as z:assert np.array_equal(z['x'],x) and np.array_equal(z['y'],y)
out['checkpoint_archive']=hashlib.sha256(buf.getvalue()).hexdigest()
print(json.dumps({'python':sys.version.split()[0],'numpy':np.__version__,'results':out},sort_keys=True))
