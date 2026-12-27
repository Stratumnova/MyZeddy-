"""Package verified *developer* outputs, not the public or training-ready release."""
from pathlib import Path
import hashlib, zipfile, subprocess, shutil, argparse
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'dist';OUT.mkdir(exist_ok=True)
files={}
def add(p,n):files[n]=p.read_bytes()
for app,name in [('pet','MyZeddy-standalone-dev.apk'),('school','ZeddyWorkshop-standalone-dev.apk')]:
    p=ROOT/app/'build/outputs/apk/debug'/f'{app}-debug.apk'
    subprocess.run(['apksigner','verify',str(p)],check=True)
    add(p,name)
for p in (ROOT/'docs').iterdir():
    if p.is_file():add(p,p.name)
for p in (ROOT/'source-engine/z111/curriculum/reference').rglob('*'):
    if p.is_file():add(p,'Materials/'+p.relative_to(ROOT/'source-engine/z111/curriculum/reference').as_posix())
# Include exact approved row transformation only as draft, not released plan.
import json
rows=json.loads((ROOT/'source-engine/z111/curriculum/sets/set1.json').read_text())
rows=[[k,q+('' if i<50 else '.' if i<90 else ' .'),a+('' if i<50 else '.' if i<90 else ' .')] for i,(k,q,a) in enumerate(rows)]
files['Materials/Starter-Set-1-DRAFT.json']=json.dumps(rows,ensure_ascii=False,indent=2).encode()
# Include tracked exact source only; no cache, build products, local secrets or private models.
for rel in subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0'):
    if rel and rel not in ('docs/START-HERE-DRAFT.pdf','docs/AI-HANDOFF.md'):
        add(ROOT/rel,'Source/'+rel)
files['README-FIRST.txt']=b'''ZEDDYBASE STANDALONE DEVELOPMENT PACKAGE - NOT PUBLIC OR TRAINING-READY
Both debug APKs have distinct package IDs and share the embedded runtime in MyZeddy.
Install MyZeddy first, Workshop second. No training, rollback, or release is enabled.
Do not use this package to begin Seed 0. The 17 numerical and six APK-bytecode fixture suites passed; the final launch audit and backup/restore are pending.
No trained reference model is included. No root, PIT, or separate Python is intended at runtime.
This archive includes source and educational materials; review licensing before distribution.
'''
files['MANIFEST.sha256']=''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name,data in sorted(files.items())).encode()
parser=argparse.ArgumentParser();parser.add_argument('--audit-copy',action='store_true');args=parser.parse_args()
target=OUT/('MyZeddy-Standalone-DEV-0.1.4-audited.zip' if args.audit_copy else 'MyZeddy-Standalone-DEV-0.1.4.zip')
if target.exists(): raise FileExistsError(target)
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for n,b in sorted(files.items()):z.writestr(n,b)
with zipfile.ZipFile(target) as z:
    assert not z.testzip()
    for n,b in files.items():assert hashlib.sha256(z.read(n)).digest()==hashlib.sha256(b).digest()
print(target, len(files),target.stat().st_size,hashlib.sha256(target.read_bytes()).hexdigest())
