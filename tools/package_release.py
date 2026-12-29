"""Build the preflight archive from exact signed, tested APKs, not test APKs or secrets."""
from pathlib import Path
import argparse,hashlib,subprocess,zipfile,json
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('apk_dir',type=Path);p.add_argument('public_cert',type=Path);p.add_argument('version');a=p.parse_args()
files={}
def add(path,name):files[name]=path.read_bytes()
fp='c8139a23f7c90f7a2790762ea7d08aab07d6e4b39916acece5c7bd48a9df0175'
assert hashlib.sha256(a.public_cert.read_bytes()).hexdigest()==fp
for name in ('MyZeddy.apk','ZeddyWorkshop.apk'):
    path=a.apk_dir/name
    assert fp in subprocess.check_output(['apksigner','verify','--print-certs',str(path)],text=True).lower()
    add(path,name)
add(a.public_cert,'Zeddybase-release-public.der')
add(root/'tools/assistant_client.py','Tools/assistant_client.py')
for name in ('START-HERE.md','START-HERE.pdf','CONNECT-AN-AI.md','CONNECT-AN-AI.pdf','SIGNING.md','AI-HANDOFF.md','WEB-TOOLS.md','ARCHITECTURE.md','BUILD.md','RESEARCH-HISTORY.md','UNICODE-LICENSE.txt','Zeddy101.md','Zeddy101.pdf','SEALED-EXAMS.md','SEALED-EXAMS.pdf','exam-template.json','HARDWARE-GUARDS.md'):
    add(root/'docs'/name,name)
for path in (root/'source-engine/z111/curriculum/reference').rglob('*'):
    if path.is_file():add(path,'Materials/'+path.relative_to(root/'source-engine/z111/curriculum/reference').as_posix())
for name in ('LICENSE','README.md','MODEL_CARD.md','CITATION.cff'):
    add(root/name,name)
for path in (root/'Materials').rglob('*'):
    if path.is_file():add(path,'Materials/'+path.relative_to(root/'Materials').as_posix())
rows=json.loads((root/'source-engine/z111/curriculum/sets/set1.json').read_text())
rows=[[k,q+('' if i<50 else '.' if i<90 else ' .'),a+('' if i<50 else '.' if i<90 else ' .')] for i,(k,q,a) in enumerate(rows)]
files['Materials/Starter-Set-1-APPROVED.json']=json.dumps(rows,ensure_ascii=False,indent=2).encode()
with zipfile.ZipFile(root/'vendor/numpy224/numpy-2.2.4-cp313-cp313-android_26_arm64_v8a.whl') as z:
    for name in z.namelist():
        if not name.endswith('/') and any(x in Path(name).name.upper() for x in ('LICENSE','NOTICE','COPYING')):
            files['ThirdParty/NumPy/'+name]=z.read(name)
for notice in (root/'docs/ThirdParty').iterdir():
    if notice.is_file():add(notice,'ThirdParty/'+notice.name)
files['MANIFEST.sha256']=''.join(f'{hashlib.sha256(b).hexdigest()}  {n}\n' for n,b in sorted(files.items())).encode()
files={f"MyZeddy-Standalone-{a.version}/{name}":data for name,data in files.items()}
out=root/'dist'/f'MyZeddy-Standalone-{a.version}.zip'
with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
    for n,b in sorted(files.items()):z.writestr(n,b)
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    assert set(z.namelist())==set(files)
    for n,b in files.items():assert hashlib.sha256(z.read(n)).digest()==hashlib.sha256(b).digest()
print(out, len(files), out.stat().st_size, hashlib.sha256(out.read_bytes()).hexdigest())
