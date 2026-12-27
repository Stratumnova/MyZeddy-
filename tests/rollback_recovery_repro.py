"""Read original test fixture builder; no training. Reproduce one recovery flaw."""
from pathlib import Path
p=Path('/var/local/pit/lab/zeddybase/z111/engine/test_rollback.py')
text=p.read_text().split('# --- list and plan are read-only')[0]
ns={'__file__':str(p)}
exec(compile(text,str(p),'exec'),ns)
t,rb,py=ns['t'],ns['rb'],ns['py']
code,p=rb(t,'plan','50');assert code==0
dg=p['digest'];r=py(t,f'import rollback as rb\ntry:rb.apply(50,"{dg}",_fault="moving")\nexcept RuntimeError as e:print("FAULT",e)')
assert 'FAULT test fault at moving' in r.stdout
m=p['plan']['moves'][0];src,dst=Path(m['src']),Path(m['dst'])
assert not src.exists() and dst.exists()
dst.unlink() # only the intentionally damaged throwaway test file
code,result=rb(t,'recover')
print('Missing on both sides: recovery exit',code,'reported ok',result.get('ok'),'file restored',src.exists())
assert code==0 and result['ok'] and not src.exists()
print('CONFIRMED: recover falsely marks incomplete restore successful; block deployment.')
