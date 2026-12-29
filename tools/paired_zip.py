"""Bundle signed 0.2.9 releases under one folder per edition. Run from repo root."""
from pathlib import Path
import hashlib, zipfile, sys
out=Path(sys.argv[1])
for edition in ('GitHub','Owner'):
    prefix='MyZeddy-'+edition+'-0.2.9'
    apks=[out/(app+'-'+edition+'.apk') for app in ('MyZeddy','ZeddyWorkshop')]
    parts={'START-HERE.txt':Path('docs/START-HERE.md').read_bytes(),'BUTTONS.md':Path('docs/BUTTONS.md').read_bytes()}
    parts['SHA256SUMS.txt']=''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in apks).encode()
    for p in apks:parts[p.name]=p.read_bytes()
    for p in [Path('LICENSE'),*sorted(Path('docs/ThirdParty').glob('*'))]:
        if p.is_file():parts['Notices/'+p.name]=p.read_bytes()
    with zipfile.ZipFile(out/(prefix+'.zip'),'w') as z:
        for n,data in parts.items():
            entry=zipfile.ZipInfo(prefix+'/'+n,(2026,12,29,0,0,0))
            entry.external_attr=0o100644 << 16
            z.writestr(entry,data)
    with zipfile.ZipFile(out/(prefix+'.zip')) as z:
        assert not z.testzip()
        assert all(n.startswith(prefix+'/') for n in z.namelist())
