'''Immutable owner approval journal candidate. Single trusted writer; no live integration.'''
import os,json,hashlib,tempfile
from pathlib import Path
from governance_checkpoint import publish_noreplace
def record(directory,row):
    directory=Path(directory)
    if type(row['amount']) is not int or row['amount'] not in (50,200,500) or type(row['approval']) is not int or row['approval']<1:raise ValueError('invalid approval')
    if type(row['group']) is not int or row['group']<1:raise ValueError('invalid group')
    raw=json.dumps(row,sort_keys=True,separators=(',',':')).encode()
    dest=directory/('approval-%d-%d.json'%(row['group'],row['approval']))
    fd,tmp=tempfile.mkstemp(dir=directory,prefix='.pending-')
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        try:publish_noreplace(tmp,dest)
        except FileExistsError:
            if dest.read_bytes()!=raw:raise ValueError('conflicting approval')
        dfd=os.open(directory,os.O_RDONLY)
        try:os.fsync(dfd)
        finally:os.close(dfd)
    finally:Path(tmp).unlink(missing_ok=True)
    return hashlib.sha256(raw).hexdigest()
