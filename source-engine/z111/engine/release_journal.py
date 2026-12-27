"""Recoverable release publishing (Zeddybase Batch 01, E07; remediation R2, R7). A release changes several files (plan, run
file, settings, integrity manifest). Renaming them one by one is not atomic, so every release goes through this journal:

  1. take the release lock (one lock for release, continue, owner settings, recovery and trainer startup);
  2. recover any journal left by a crash, and refuse if it cannot be recovered;
  3. stage: copy the OLD bytes of every file (or note that it did not exist) and the NEW bytes into the journal, fsync;
  4. write journal.json with state "prepared" (atomic rename, fsync);
  5. swap each file in (temp file in the same folder, fsync, rename, fsync the folder);
  6. write journal.json with state "committed" (atomic); then rename the journal folder to a ".done" tombstone (fsync) and
     delete the tombstone.

Recovery validates the WHOLE journal before touching any file (R7): schema, state exactly "prepared" or "committed", every
path inside the repo, and every backup it would need present and matching its digest. If every file already equals the
state it should have, it only cleans up (even if copies were lost in an interrupted cleanup). Otherwise a committed journal
is rolled FORWARD (every file made equal to its new bytes) and a prepared one rolled BACK (old bytes restored, files that did
not exist removed), then every file is checked again. Anything ambiguous refuses and nothing may start.
publish() only writes the paths the caller allows; paths marked new-only must not exist (R2). The trainer holds the lock
(shared) for the whole run, so no release can change files under it, and it refuses to start while a journal exists."""
import fcntl, hashlib, json, os, shutil, time
from pathlib import Path

LOCK_NAME = '.release.lock'
JOURNAL_NAME = '.release-journal'
TOMB_NAME = '.release-journal.done'
STATES = ('prepared', 'committed')


class ReleaseError(RuntimeError):
    pass


def sha(b): return hashlib.sha256(b).hexdigest()


def _fsync_dir(d):
    fd = os.open(d, os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)


def _write_atomic(p, data):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f'.{p.name}.release-tmp')
    with open(tmp, 'wb') as f:
        f.write(data); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p); _fsync_dir(p.parent)


class Lock:
    """The release lock: exclusive for release/continue/owner settings/recovery, shared for a trainer. Never waits."""
    def __init__(self, engine, shared=False):
        self.path = Path(engine) / LOCK_NAME; self.shared = shared; self.f = None
    def __enter__(self):
        self.f = open(self.path, 'a')
        try: fcntl.flock(self.f, (fcntl.LOCK_SH if self.shared else fcntl.LOCK_EX) | fcntl.LOCK_NB)
        except BlockingIOError:
            self.f.close(); self.f = None
            raise ReleaseError('a release or a running trainer holds the release lock; try again when it is finished')
        return self
    def __exit__(self, *a):
        if self.f: fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close(); self.f = None


def journal_dir(engine): return Path(engine) / JOURNAL_NAME


def pending(engine): return journal_dir(engine).exists()


def _inside(repo, rel):
    """Repo-relative path that resolves inside the repo, or None."""
    if not isinstance(rel, str) or not rel or rel.startswith('/') or '\\' in rel or '..' in Path(rel).parts: return None
    p = (Path(repo) / rel).resolve(); r = Path(repo).resolve()
    return p if str(p).startswith(str(r) + os.sep) else None


def _cleanup(engine, jd):
    tomb = Path(engine) / TOMB_NAME
    if tomb.exists(): shutil.rmtree(tomb)
    os.replace(jd, tomb); _fsync_dir(engine)
    shutil.rmtree(tomb); _fsync_dir(engine)


def _load(jd, repo):
    try: j = json.loads((jd / 'journal.json').read_text())
    except (OSError, ValueError): raise ReleaseError('release journal unreadable; nothing may start (owner attention needed)')
    if not isinstance(j, dict) or j.get('state') not in STATES or not isinstance(j.get('files'), list) or not j['files']:
        raise ReleaseError(f'release journal has an unknown state or shape ({j.get("state") if isinstance(j, dict) else "?"}); nothing may start')
    for e in j['files']:
        if not (isinstance(e, dict) and isinstance(e.get('new_sha256'), str) and (e.get('old_sha256') is None or isinstance(e.get('old_sha256'), str))):
            raise ReleaseError('release journal entry malformed; nothing may start')
        if _inside(repo, e.get('path')) is None: raise ReleaseError(f'release journal names a path outside the repo ({e.get("path")!r}); nothing may start')
    return j


def recover(engine, repo):
    """Finish or undo a journal left by a crash. Caller holds the exclusive lock. Returns what was done."""
    engine = Path(engine); jd = journal_dir(engine); tomb = engine / TOMB_NAME
    if tomb.exists() and not jd.exists():                 # a completed release whose cleanup was interrupted
        shutil.rmtree(tomb); _fsync_dir(engine); return 'clean (finished an interrupted cleanup)'
    if not jd.exists(): return 'clean'
    if not (jd / 'journal.json').exists():                # crashed while staging: no file is touched before journal.json exists
        _cleanup(engine, jd); return 'staging discarded (no file had been changed)'
    j = _load(jd, repo); forward = j['state'] == 'committed'
    want = [e['new_sha256'] if forward else e['old_sha256'] for e in j['files']]
    def have(e):
        t = Path(repo) / e['path']; return sha(t.read_bytes()) if t.exists() else None
    if all(have(e) == w for e, w in zip(j['files'], want)):
        _cleanup(engine, jd); return 'rolled forward: the committed release is complete' if forward else 'rolled back: the previous release is restored'
    copies = []
    for k, (e, w) in enumerate(zip(j['files'], want)):    # validate every needed backup BEFORE touching any file
        if w is None: copies.append(None); continue
        c = jd / ('new' if forward else 'old') / str(k)
        if not c.is_file() or sha(c.read_bytes()) != w:
            raise ReleaseError(f'journal copy of {e["path"]} is missing or damaged; no file was changed and nothing may start (owner attention needed)')
        copies.append(c.read_bytes())
    for e, w, data in zip(j['files'], want, copies):
        t = Path(repo) / e['path']
        if w is None:
            if t.exists(): t.unlink(); _fsync_dir(t.parent)
        elif have(e) != w: _write_atomic(t, data)
    for e, w in zip(j['files'], want):
        if have(e) != w: raise ReleaseError(f'{e["path"]} does not match the journal after recovery; nothing may start')
    _cleanup(engine, jd)
    return 'rolled forward: the committed release is complete' if forward else 'rolled back: the previous release is restored'


def publish(engine, repo, files, allowed=None, new_only=(), _fault=None):
    """Publish {repo-relative path: new bytes} as one release. Caller holds the exclusive lock and has run recover().
    allowed: the only paths this release may write (None: no restriction, for tests); new_only: paths that must not exist yet.
    _fault names a step at which to stop with an error (tests only: proves recovery at every step)."""
    engine = Path(engine); repo = Path(repo); jd = journal_dir(engine)
    if jd.exists() or (engine / TOMB_NAME).exists(): raise ReleaseError('a release journal exists; recover first')
    def fault(step):
        if _fault == step: raise ReleaseError(f'test fault at {step}')
    items = []
    for rel, data in files.items():
        p = _inside(repo, rel)
        if p is None: raise ReleaseError(f'{rel}: outside the repo')
        if allowed is not None and rel not in allowed: raise ReleaseError(f'{rel}: this release may not write that file')
        if rel in new_only and (p.exists() or (repo / rel).is_symlink()): raise ReleaseError(f'{rel}: already exists; a release never overwrites it')
        old = p.read_bytes() if p.exists() else None
        items.append((rel, old, data))
    (jd / 'old').mkdir(parents=True); (jd / 'new').mkdir(); _fsync_dir(jd); _fsync_dir(engine)
    for k, (rel, old, new) in enumerate(items):
        if old is not None: _write_atomic(jd / 'old' / str(k), old)
        _write_atomic(jd / 'new' / str(k), new)
        if k == 0: fault('staging')
    j = dict(state='prepared', created=time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()),
             files=[dict(path=rel, old_sha256=sha(old) if old is not None else None, new_sha256=sha(new)) for rel, old, new in items])
    _write_atomic(jd / 'journal.json', json.dumps(j, indent=1).encode()); fault('prepared')
    for k, (rel, old, new) in enumerate(items):
        _write_atomic(repo / rel, new)
        if k == 0: fault('swapping')
    fault('swapped')
    j['state'] = 'committed'; _write_atomic(jd / 'journal.json', json.dumps(j, indent=1).encode()); fault('committed')
    tomb = engine / TOMB_NAME; os.replace(jd, tomb); _fsync_dir(engine); fault('cleanup')
    shutil.rmtree(tomb); _fsync_dir(engine)
    return [rel for rel, _, _ in items]
