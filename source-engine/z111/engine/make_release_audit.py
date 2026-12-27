"""Integrity manifest release-audit.json: the sha256 of every engine .py/.json file, every src/core dependency and the run id.
Zeddybase Batch 01 (E07): a release builds the manifest with manifest_bytes(), from the NEW bytes of the files it is about to
publish, and publishes it in the same journal (release_journal.py). Run on its own, this tool also publishes through the
journal, under the release lock. The trainer refuses to start if an engine file is missing from the manifest or differs."""
import hashlib, json, sys
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
MANIFEST = 'z111/engine/release-audit.json'


def manifest_bytes(engine=E, repo=REPO, overrides=None):
    """Manifest for the engine as it will be once `overrides` ({repo-relative path: new bytes}) are published."""
    engine = Path(engine); repo = Path(repo); overrides = dict(overrides or {})
    rel = lambda p: p.resolve().relative_to(repo.resolve()).as_posix()
    names = {p.name for p in engine.iterdir() if p.is_file() and p.suffix in ('.py', '.json') and p.name != 'release-audit.json'}
    names |= {Path(k).name for k in overrides if Path(k).parent.as_posix() == rel(engine) and Path(k).suffix in ('.py', '.json')
              and Path(k).name != 'release-audit.json'}
    locked = {}
    for n in sorted(names):
        b = overrides.get(rel(engine / n))
        locked[n] = hashlib.sha256(b if b is not None else (engine / n).read_bytes()).hexdigest()
    deps = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((repo / 'src/core').glob('*.py'))}
    run_bytes = overrides.get(rel(engine / 'r12-run.json'))
    run_id = json.loads(run_bytes if run_bytes is not None else (engine / 'r12-run.json').read_text())['run_id']
    return (json.dumps(dict(run=run_id, locked_sha256=locked, dependency_sha256=deps), indent=2) + '\n').encode()


if __name__ == '__main__':
    sys.path.insert(0, str(E))
    import release_journal as rj
    try:
        with rj.Lock(E):
            done = rj.recover(E, REPO)
            if done != 'clean': print('recovered an interrupted release first:', done)
            b = manifest_bytes()
            rj.publish(E, REPO, {MANIFEST: b})
    except rj.ReleaseError as e: raise SystemExit(str(e))
    d = json.loads(b); print(len(d['locked_sha256']), 'engine files,', len(d['dependency_sha256']), 'dependencies')
