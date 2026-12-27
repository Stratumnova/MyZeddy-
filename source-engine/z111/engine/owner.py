"""zeddy111 owner controls (Zed). This is the control panel.
  python3 -I z111/engine/owner.py status        last save, running or not, any growth pause waiting
  python3 -I z111/engine/owner.py start         launch the trainer (core 4); it waits until the trainer has passed its start
                                                checks (or refused, with the reason), then starts the exam watcher (core 5)
  python3 -I z111/engine/owner.py start-watcher start the exam watcher for a trainer that is confirmed running
  python3 -I z111/engine/owner.py stop          stop right after the next committed save (every 25 lessons): nothing lost
  python3 -I z111/engine/owner.py stop --now    stop before the next lesson; lessons since the last save run again on restart
  python3 -I z111/engine/owner.py stop --clear  archive a leftover stop request (a stopped run refuses to start while one waits)
  python3 -I z111/engine/owner.py stop-at 200   the run stops after committing save 200 (a multiple of 25, up to lessons)
  python3 -I z111/engine/owner.py presleep on   pause before each Sleep (every 100th lesson): saves, stops; off / status
  python3 -I z111/engine/owner.py sleep         approve the waiting Sleep; then start: it runs that Sleep once and goes on
  python3 -I z111/engine/owner.py grow 50       answer a growth pause with +50 (or 200 / 500); then start
  python3 -I z111/engine/owner.py prune         use-rule prune at the last save, applied when it next starts
  python3 -I z111/engine/owner.py set stop_share 0.01        change a training setting at a pause (logged):
        stop_share / space_share (above 0; at most 1.0 in owner mode, half the plan's fair share in auto_balanced), reward_step_pct 1-5, steep_hit_points 1-5,
        steep_hit_cap_per_set 1-20
  python3 -I z111/engine/owner.py watch add i:115:13         put a weight on the watch list (33% special reward cap); watch remove KEY
Run from the repo root (/var/local/pit/lab/zeddybase)."""
import sys, os, json, time, signal, subprocess
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path[:0] = [str(E), str(REPO)]
cfg = json.loads((E / 'r12-run.json').read_text()); R = Path(cfg['run_dir']); LOG = R.parent / (R.name + '.launch.log')
ENV = dict(PATH='/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', HOME='/root', PYTHONDONTWRITEBYTECODE='1')
import run_control as rc   # Zeddybase Batch 03: stop requests, pre-Sleep pause, stop_at
import proc_match as pm   # Zeddybase R6: confirmed vs ambiguous matches; only confirmed processes are ever signalled
KIND = {}
def procs(what):
    """Busy check: PIDs that are, or might be, THIS repo's `what` (confirmed + ambiguous). Never used to choose a signal target."""
    c, a = pm.scan(REPO, what, KIND[what]); return sorted(c) + a
TRAINER = 'z111/engine/r12_launch.py'; WATCH = 'z111/exam/exam_watch.sh'
START_WAIT = 900   # seconds owner.py start waits for the trainer's start checks (a big save can take minutes to load)
KIND.update({TRAINER: 'python', WATCH: 'bash'})
def saves(): return sorted(int(p.stem.split('-')[1]) for p in R.glob('joint-*.json')) if R.exists() else []
def now(): return time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
def waiting():
    try: return rc.pending_presleep(R)
    except rc.ControlError as e: raise SystemExit(str(e))
def note(s):
    R.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open('a') as f: f.write(f'\n=== owner.py: {s}, {time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())} ===\n')
cmd = sys.argv[1:] or ['status']
if cmd[0] in ('start', 'start-watcher', 'stop-at', 'presleep', 'sleep', 'grow', 'prune', 'set', 'watch') and cmd[1:2] != ['status']:
    _why = rc.rollback_problem(R)   # 2026-12-27: no owner change of the run, its plan or settings on a half-done rollback
    if _why: raise SystemExit(f'{cmd[0]} refused: {_why}')
if cmd[0] == 'status':
    s = saves(); pause = R / 'owner-pause.json'
    tc_, ta_ = pm.scan(REPO, TRAINER, 'python')
    print(json.dumps(dict(run=cfg['run_id'], lessons=cfg['lessons'], last_save=s[-1] if s else None, running=bool(tc_), unconfirmed=len(ta_),
                          exam_watcher=bool(procs(WATCH)), growth_pause=json.loads(pause.read_text()) if pause.exists() and not procs(TRAINER) else None,
                          plan=cfg['curriculum_file'], stop_at=cfg.get('stop_at'), presleep_pause=rc.presleep_on(R),
                          waiting_before_sleep=(waiting() or [None])[0], stop_request=rc.read_stop(R),
                          trainer_started=(lambda x: x if rc.started_matches(x, R.name, tc_) else None)(rc.read_started(R))), indent=1))
elif cmd[0] in ('start', 'start-watcher'):
    def watcher():
        if not procs(WATCH):
            subprocess.Popen(['/bin/bash', WATCH], cwd=str(REPO), env=ENV, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    if cmd[0] == 'start-watcher':
        c_, _ = pm.scan(REPO, TRAINER, 'python'); x = rc.read_started(R)
        if not rc.started_matches(x, R.name, c_): raise SystemExit('no trainer is confirmed running past its start checks (run, PID and PID start time): the watcher was not started')
        watcher(); print('exam watcher running'); raise SystemExit(0)
    if procs(TRAINER): raise SystemExit('already running')
    note('start'); lf = open(LOG, 'a')   # Batch 04: report what really happened, never "started" before the checks pass
    import secrets   # Batch 04 (C3): a per-launch nonce; only a marker carrying it is this launch's (no PID-reuse confusion)
    nonce = secrets.token_hex(16)
    p = subprocess.Popen(['python3', '-I', TRAINER, 'launch'], cwd=str(REPO), env=dict(ENV, ZEDDY_LAUNCH_NONCE=nonce), stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
    t0 = time.time(); x = None; mine = False
    while time.time() - t0 < START_WAIT:
        x = rc.read_started(R) if R.exists() else None
        mine = rc.started_for_launch(x, R.name, p.pid, nonce)
        if mine: break
        if p.poll() is not None: break
        time.sleep(1)
    if mine and p.poll() is None:
        watcher()
        print(f"running: the trainer passed its start checks at save {x['save']}" + (f", and runs the approved Sleep of lesson {x['resuming_sleep']} first" if x.get('resuming_sleep') else '') + f"; it stops at save {x['stop_at']}. Exam watcher running.")
    elif p.poll() is not None:
        tail = [l for l in LOG.read_text(errors='replace').rsplit('=== owner.py: start', 1)[-1].splitlines() if l.strip()]
        why = next((l for l in reversed(tail) if 'Error' in l or 'refused' in l or 'SystemExit' in l), tail[-1] if tail else '')
        if mine:   # it passed its checks (this launch's nonce) and finished quickly: the watcher still examines its saves
            watcher(); print(f'the trainer passed its start checks at save {x["save"]} and has already ended (exit {p.returncode}): {why.strip()[:300]}. Exam watcher running for its saves.')
        else: raise SystemExit(f'launch refused (exit {p.returncode}): {why.strip()[:300]}. Nothing else was started.')
    else:
        raise SystemExit(f'the trainer is still running its start checks after {START_WAIT} s; no exam watcher was started. owner.py status shows when it runs; then owner.py start-watcher.')
elif cmd[0] == 'stop':
    mode = cmd[1] if len(cmd) > 1 else ''
    if len(cmd) > 2 or mode not in ('', '--now', '--clear'): raise SystemExit('owner.py stop [--now | --clear]')
    confirmed, ambiguous = pm.scan(REPO, TRAINER, 'python')
    if mode == '--clear':
        if confirmed or ambiguous: raise SystemExit('the trainer is (or might be) running: --clear is only for a stopped run')
        if not (R / rc.STOP).exists(): raise SystemExit('no stop request to clear')
        d = rc.archive(R / rc.STOP, f'owner-stop-cleared-{time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())}.json')
        note(f'stop request cleared -> {d.name}'); print(f'stop request archived as {d.name}'); raise SystemExit(0)
    if not confirmed:
        w = waiting()
        if ambiguous: raise SystemExit(f'{len(ambiguous)} process(es) might be this trainer but could not be confirmed; nothing was written or signalled')
        raise SystemExit(f'not running (paused before the Sleep of lesson {w[0]}: owner.py sleep approves it)' if w else 'not running')
    if mode == '--now':
        note('stop --now'); sent = 0
        for p, started in confirmed.items():
            if pm.still_same(REPO, TRAINER, 'python', p, started): os.kill(p, signal.SIGTERM); sent += 1   # checked again just before the signal
        print(f'stop --now sent to {sent} process(es): it ends before the next lesson (a Sleep finishes first); the last save is kept and the lessons since it run again on restart')
    else:
        if len(confirmed) != 1: raise SystemExit(f'{len(confirmed)} trainer processes confirmed: expected one; nothing was written')
        (p, started), = confirmed.items()
        if (R / rc.STOP).exists(): raise SystemExit('a stop request is already waiting for this run: it stops at the next committed save')
        if not pm.still_same(REPO, TRAINER, 'python', p, started): raise SystemExit('the trainer process changed; nothing was written')
        rid = f'{p}-{time.time_ns()}'
        rc.write_atomic(R / rc.STOP, dict(operator='Zed', action='stop', run_id=R.name, pid=p, pid_start=started, request_id=rid, time=now()))
        note(f'stop requested ({rid})')
        print('stop requested: the trainer stops right after its next committed save (every 25 lessons; after the Sleep\'s save if a Sleep is running). Nothing is lost.')
elif cmd[0] == 'stop-at':
    if len(cmd) != 2 or not cmd[1].isdigit(): raise SystemExit('owner.py stop-at N  (N a multiple of 25, 0 < N <= lessons)')
    if procs(TRAINER): raise SystemExit('stop the run first: stop_at changes only while the run is stopped')
    import release_journal as rj, make_release_audit as mra   # the same lock and journal as owner.py set
    try: _held = rj.Lock(E).__enter__()
    except rj.ReleaseError as e: raise SystemExit(f'stop-at refused: {e}')
    try: _done = rj.recover(E, REPO)
    except rj.ReleaseError as e: raise SystemExit(f'stop-at refused: {e}')
    if procs(TRAINER): raise SystemExit('stop the run first: stop_at changes only while the run is stopped')
    cfg = json.loads((E / 'r12-run.json').read_text()); old = cfg.get('stop_at'); new = int(cmd[1])
    why = rc.stop_at_problem(dict(cfg, stop_at=new))
    if why: raise SystemExit(f'stop-at refused: {why}')
    s = saves()
    if s and new < s[-1]: raise SystemExit(f'stop-at refused: {new} is below the last save {s[-1]}; a run is never rolled back')
    w = waiting()   # Batch 04 (B3-R1): the waiting Sleep commits its own save; stop_at may not be below it
    if w and new < w[0]: raise SystemExit(f'stop-at refused: {new} is below the waiting Sleep of lesson {w[0]}; its approved Sleep commits save {w[0]} (use {w[0]} or higher)')
    cfg['stop_at'] = new
    files = {'z111/engine/r12-run.json': (json.dumps(cfg, indent=2, ensure_ascii=False) + '\n').encode()}
    files[mra.MANIFEST] = mra.manifest_bytes(E, REPO, overrides=files)
    try: rj.publish(E, REPO, files, allowed=set(files))
    except rj.ReleaseError as e: raise SystemExit(f'stop-at refused: {e}')
    note(f'stop_at: {old} -> {new}'); print(f'stop_at: {old} -> {new}' + (' (the last save: nothing will train)' if s and new == s[-1] else ''))
elif cmd[0] == 'presleep':
    arg = cmd[1] if len(cmd) > 1 else 'status'; f = R / rc.PRESLEEP
    if len(cmd) > 2 or arg not in ('on', 'off', 'status'): raise SystemExit('owner.py presleep on | off | status')
    if arg == 'on':
        R.mkdir(parents=True, exist_ok=True)   # an intentional owner setting in the run's own folder
        rc.write_atomic(f, dict(operator='Zed', presleep=True, time=now())); note('pre-Sleep pause on')
        print('pre-Sleep pause ON: at each 100th lesson the trainer saves before the Sleep and stops; owner.py sleep approves that Sleep')
    elif arg == 'off':
        if f.exists(): f.unlink(); note('pre-Sleep pause off')
        w = waiting()
        print('pre-Sleep pause OFF' + (f' (the pause already waiting at lesson {w[0]} stays until owner.py sleep)' if w else ''))
    else:
        w = waiting(); print(json.dumps(dict(presleep_pause=rc.presleep_on(R), waiting_before_sleep=w[0] if w else None), indent=1))
elif cmd[0] == 'sleep':
    if procs(TRAINER): raise SystemExit('the run is running; a Sleep approval is only for a run paused before its Sleep')
    w = waiting()
    if not w: raise SystemExit('no pre-Sleep pause is waiting')
    step, marker = w; m = json.loads(marker.read_bytes())
    rc.write_atomic(R / rc.APPROVAL, dict(operator='Zed', action='run_sleep', run_id=R.name, step=step, marker=marker.name,
                                          marker_sha256=rc.digest(marker), parent=m['parent'], time=now()))
    note(f'Sleep of lesson {step} approved'); print(f'Sleep of lesson {step} approved; now: owner.py start (it runs that Sleep once, saves lesson {step}, then goes on)')
elif cmd[0] == 'grow':
    amount = int(cmd[1]) if len(cmd) > 1 else 50
    if amount not in (50, 200, 500): raise SystemExit('grow 50, 200 or 500')
    if procs(TRAINER): raise SystemExit('the run is running; a growth decision is only for a paused run')
    req = json.loads((R / 'owner-pause.json').read_text())
    (R / 'owner-decision.json').write_text(json.dumps(dict(operator='Zed', action='allow_growth', request=req, amount=amount), indent=1))
    note(f'grow +{amount} for approval {req["approval"]} at lesson {req["step"]}'); print(f'+{amount} written for approval {req["approval"]}; now: owner.py start')
elif cmd[0] == 'prune':
    if procs(TRAINER): raise SystemExit('stop the run first')
    if waiting(): raise SystemExit('paused before a Sleep: a prune applies at a committed save; approve the Sleep first (owner.py sleep)')
    from governance_checkpoint import digest
    s = saves()[-1]
    d = dict(operator='Zed', action='prune', run_id=R.name, step=s, checkpoint_sha256=digest(R / f'neural-{s:05d}.npz'), method='use_rule')
    (R / 'owner-boundary-prune.json').write_text(json.dumps(d)); note(f'use-rule prune ordered at save {s}')
    print(f'prune ordered at save {s}; it is applied when the run next starts (owner.py start)')
elif cmd[0] in ('set', 'watch'):
    if procs(TRAINER): raise SystemExit('stop the run first: settings change only at a pause')
    if waiting(): raise SystemExit('paused before a Sleep: the snapshot is bound to the settings it was saved with; approve the Sleep first (owner.py sleep)')
    import release_journal as rj, make_release_audit as mra   # Zeddybase R5: exclusive release lock, re-read, one journal entry
    try: _held = rj.Lock(E).__enter__()   # held until this command ends; a running trainer holds it shared, so this refuses
    except rj.ReleaseError as e: raise SystemExit(f'settings refused: {e}')
    try: _done = rj.recover(E, REPO)
    except rj.ReleaseError as e: raise SystemExit(f'settings refused: {e}')
    if procs(TRAINER): raise SystemExit('stop the run first: settings change only at a pause')
    if waiting(): raise SystemExit('paused before a Sleep: the snapshot is bound to the settings it was saved with; approve the Sleep first (owner.py sleep)')   # Batch 04 (C2): again, under the lock
    cfg = json.loads((E / 'r12-run.json').read_text())
    sf = E / 'z111-settings.json'; st = json.loads(sf.read_text())
    if cmd[0] == 'set':
        if len(cmd) != 3: raise SystemExit(__doc__)
        name, raw = cmd[1], cmd[2]; old = st.get(name)
        if name in ('stop_share', 'space_share'):
            import share_policy  # Zeddybase Batch 01: the same check as release and the trainer
            if not cfg.get('curriculum_file'): raise SystemExit('no plan is released yet: shares are checked against a released plan')
            rows = json.loads((REPO / cfg['curriculum_file']).read_text())
            try: new = float(raw)
            except ValueError: raise SystemExit(f'{name} must be a number, not {raw!r}')
            try: share_policy.check(dict(st, **{name: new}), rows)
            except share_policy.ShareError as e: raise SystemExit(str(e))
        elif name in ('reward_step_pct', 'steep_hit_points', 'steep_hit_cap_per_set'):
            import settings_policy   # Batch 02: whole numbers only, limits from settings-policy.json (unchanged: 1-5, 1-5, 1-20)
            try: new = settings_policy.parse_int(name, raw)
            except settings_policy.SettingsError as e: raise SystemExit(str(e))
        else: raise SystemExit('settable: stop_share space_share reward_step_pct steep_hit_points steep_hit_cap_per_set (and watch add/remove)')
        st[name] = new
    else:
        if len(cmd) != 3 or cmd[1] not in ('add', 'remove'): raise SystemExit(__doc__)
        name = 'watch_keys'; old = list(st['watch_keys']); key = cmd[2]
        import settings_policy
        why = settings_policy.watch_key_problem(key)
        if why: raise SystemExit(why)
        if cmd[1] == 'add' and key not in st['watch_keys']: st['watch_keys'].append(key)
        if cmd[1] == 'remove' and key in st['watch_keys']: st['watch_keys'].remove(key)
        new = list(st['watch_keys'])
    s = saves()
    st['changes'].append(dict(time=time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), operator='Zed', name=name, old=old, new=new, at_save=s[-1] if s else 0))
    import settings_policy   # Batch 02: the whole settings file must still be valid (same check as release and the trainer)
    try: settings_policy.validate(st)
    except settings_policy.SettingsError as e: raise SystemExit(f'settings refused: {e}')
    files = {'z111/engine/z111-settings.json': (json.dumps(st, indent=2, ensure_ascii=False) + '\n').encode()}
    files[mra.MANIFEST] = mra.manifest_bytes(E, REPO, overrides=files)
    try: rj.publish(E, REPO, files, allowed=set(files))
    except rj.ReleaseError as e: raise SystemExit(f'settings refused: {e}')
    note(f'setting {name}: {old} -> {new}'); print(f'{name}: {old} -> {new} (logged in z111-settings.json changes)')
else: raise SystemExit(__doc__)
