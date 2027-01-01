"""Copy unchanged local ZIP records verbatim. Only replace reviewed engine code."""
from pathlib import Path
import hashlib,zipfile,copy
src=Path('tools/runtime-base/runtime.zip')
assert hashlib.sha256(src.read_bytes()).hexdigest()=='56c7d70d0aadb2415376c87eefcbabd3ea03ac6aa36250ba8895f8b273bc3dda'
dest=Path('pet/build/answer-assets')
dest.mkdir(exist_ok=True,parents=True)
patch={'z111/engine/'+name for name in ('completion_candidate.py','byte_tracking.py')}
with zipfile.ZipFile(src) as old,zipfile.ZipFile(dest/'runtime.zip','w') as out:
    members=sorted(old.infolist(),key=lambda x:x.header_offset)
    assert patch<=set(old.namelist())
    for entry,end in zip(members,[e.header_offset for e in members[1:]]+[old.start_dir]):
        if entry.filename in patch:
            out.writestr(zipfile.ZipInfo(entry.filename),Path('source-engine',entry.filename).read_bytes())
        else:
            info=copy.copy(entry)
            old.fp.seek(entry.header_offset)
            info.header_offset=out.fp.tell()
            out.fp.write(old.fp.read(end-entry.header_offset))
            out.start_dir=out.fp.tell()
            out.filelist.append(info)
            out.NameToInfo[info.filename]=info
digest=hashlib.sha256((dest/'runtime.zip').read_bytes()).hexdigest()
(dest/'runtime.sha256').write_text(digest+'\n')
print(digest)
