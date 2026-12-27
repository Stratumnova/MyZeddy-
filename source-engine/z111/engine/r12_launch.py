"""Zeddybase launch. Explicit only, on Zed's word. Settings in r12-run.json (the engine keeps that file name).
Remediation R1: the release lock is taken (shared) BEFORE any engine module is imported, so no release can change the run
file or settings between the moment they are read and the moment the trainer starts; the trainer then checks that what it
loaded equals the files on disk and the integrity manifest. The lock is held for the whole run."""
import os,sys,json
from pathlib import Path
E=Path(__file__).resolve().parent
sys.path[:0]=[str(E),str(E.parents[1])]
if __name__=='__main__':
    if sys.argv[1:]!=['launch']:raise SystemExit('usage: r12_launch.py launch')
    import release_journal   # standard library only: reads no setting
    try:_held=release_journal.Lock(E,shared=True).__enter__()
    except release_journal.ReleaseError as e:raise SystemExit(f'launch refused: {e}')
    if release_journal.pending(E):raise SystemExit('launch refused: an unfinished release journal exists (release_curriculum.py --recover)')
    import trainer_candidate as tc
    root=Path(tc.RUN['run_dir'])
    if root.name!=tc.RUN['run_id']:raise SystemExit('run dir/run id mismatch')
    import run_control  # Batch 03: an owner setting (owner-presleep.json) may be there before the first save
    if root.exists() and any(p.name not in run_control.OWNER_FILES for p in root.iterdir()) and not list(root.glob('joint-*.json')):raise SystemExit('run dir not empty and not an R12 chain')
    os.environ.setdefault('MYZEDDY_SLEEP_XRAY',str(root/'sleep-xray.jsonl'))
    tc.launch(root,tc.RELEASE)
