"""Release a lesson plan. Owner tool (Zeddybase Batch 01: E01, E02, E05-E08; remediation R2, R3, R4).
  python3 -I release_curriculum.py                          release the plan named in r12-run.json again
  python3 -I release_curriculum.py --use STAGED --as NAME [--exam EXAM ...] [--note TEXT]
                                                            attach a staged plan to a run that has no saves yet, then release
                                                            it (the Workshop's "Use for this run"). The plan is written as a
                                                            NEW file z111/curriculum/plans/NAME (letters, digits . _ -, .json).
                                                            Every 100-lesson set the plan completes names its sealed exam
                                                            with one --exam (a catalogued file), in order.
  python3 -I release_curriculum.py --recover                finish or undo a release that a crash interrupted
Everything is validated first (curriculum_policy.py: plan size, lessons, built-in answer checks, repeated questions, accepted
answers, every catalogued sealed exam; share_policy.py: stop/space shares; set_length 100). Only then are the new plan, the
run file, the adaptive settings and the integrity manifest published, together, as one recoverable release
(release_journal.py). A release can write ONLY those files, and never overwrites a plan, a lesson set, a sealed exam, the
accepted-answers list or anything else. A refusal or a crash leaves the previous release exactly as it was. Refused while the
run is training. Prints counts only, never exam text."""
import copy, fcntl, hashlib, json, re, sys, time
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path.insert(0, str(E))
import share_policy as sp, curriculum_policy as cp, release_journal as rj, make_release_audit as mra, settings_policy as stp

RUN_FILE = 'z111/engine/r12-run.json'; SETTINGS_FILE = 'z111/engine/z111-settings.json'
PLANS_DIR = 'z111/curriculum/plans'
NAME_RX = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}\.json')


class Refused(Exception):
    pass


def digest(rows): return hashlib.sha256(json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
def run_bytes(run): return (json.dumps(run, indent=2, ensure_ascii=False) + '\n').encode()
def plan_bytes(rows): return json.dumps(rows, ensure_ascii=False, indent=0).encode()


def training(run):
    """True if this run's trainer holds its writer lock."""
    lock = Path(run['run_dir']) / '.writer.lock'
    if not lock.exists(): return False
    with lock.open('a') as f:
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); fcntl.flock(f, fcntl.LOCK_UN); return False
        except BlockingIOError: return True


def new_plan_path(name):
    """z111/curriculum/plans/<name> for a NEW plan file: safe name, no symlink on the way, not existing (R2)."""
    base = name[len(PLANS_DIR) + 1:] if name.startswith(PLANS_DIR + '/') else name
    if '/' in base or not NAME_RX.fullmatch(base): raise Refused(f'plan name must be letters, digits, dot, dash or underscore ending in .json: {name!r}')
    d = REPO
    for part in PLANS_DIR.split('/'):
        d = d / part
        if d.is_symlink(): raise Refused(f'{d.relative_to(REPO)} is a symlink; refusing')
    if d.exists() and d.resolve() != (REPO.resolve() / PLANS_DIR): raise Refused('the plans folder does not resolve inside the repo; refusing')
    rel = f'{PLANS_DIR}/{base}'; p = REPO / rel
    if p.exists() or p.is_symlink(): raise Refused(f'{rel} already exists; a release never overwrites a plan (give another name)')
    return rel


def build(run, rows, plan_rel=None, new_plan=None):
    """Validate a prospective release. Returns ({repo-relative path: new bytes}, report, new-only paths). Writes nothing."""
    try:
        cp.check_size(len(rows) if isinstance(rows, list) else -1)
        if run['lessons'] != len(rows): raise Refused(f'the run file asks for {run["lessons"]} lessons; the plan has {len(rows)}')
        sets = run.get('sets') or []
        want = [dict(set=f'set{k + 1}', start=k * 100 + 1, end=min((k + 1) * 100, len(rows))) for k in range((len(rows) + 99) // 100)]
        if [dict(set=s.get('set'), start=s.get('start'), end=s.get('end')) for s in sets] != want:
            raise Refused('the run file sets must cover the plan in 100-lesson sets (set1 1-100, set2 101-200, ...)')
        missing = [s['set'] for s in sets if s['end'] % 100 == 0 and not s.get('exam')]
        if missing: raise Refused(f'{", ".join(missing)} end with a Sleep and need their sealed exam (--exam)')
        exams = [s['exam'] for s in sets if s.get('exam')]
        report = cp.validate(rows, REPO, exams)
        raw = (REPO / SETTINGS_FILE).read_bytes(); st = json.loads(raw); st2 = copy.deepcopy(st)
        if st2.get('set_length') != 100: raise Refused('settings set_length must be 100 (saves, Sleep and set exams are fixed at 100 lessons per set)')
        fair_x = sp.fair_share(rows); fair = sp.display(fair_x)
        if sp.mode_of(st2) == 'auto_balanced':   # Zed 2026-12-25 rule, logged; E05: refused when its 0.005 floor is above the cap
            v = sp.auto_value(fair_x)
            for k in sp.SHARES:
                if st2[k] != v:
                    st2['changes'].append(dict(time=time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), operator='auto (Zed rule: best balance)',
                                               name=k, old=st2[k], new=v, pack=run['curriculum_file'], fair_share=fair)); st2[k] = v
        if sp.mode_of(st2)=='owner':
            sp.check(st2,rows)
            for k,v in sp.character_shares(fair_x).items():
                if st2[k]!=v:
                    st2['changes'].append(dict(time=time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime()),operator='adaptive character share',name=k,old=st2[k],new=v,pack=run['curriculum_file'],fair_share=fair))
                    st2[k]=v
        sp.check(st2, rows)
        stp.validate(st2)   # Batch 02: every setting has a role and a valid value, before anything is published
    except (cp.CurriculumError, sp.ShareError, stp.SettingsError) as e: raise Refused(str(e))
    run2 = copy.deepcopy(run); run2['curriculum_sha256'] = digest(rows); run2['accepted_answers_sha256'] = report['accepted_answers_sha256']
    run2['sealed_catalog_sha256'] = report['sealed_catalog_sha256']; run2['g1_exams'] = exams
    run2['sealed_exam_file'] = exams[-1] if exams else ''
    import run_control as rnc   # Batch 03 (D01): stop_at is enforced, so it must be valid in every released run file
    why = rnc.stop_at_problem(run2)
    if why: raise Refused('stop_at: ' + why)
    why = rnc.waiting_problem(Path(run['run_dir']))   # Batch 04 (B3-R2): never release behind a waiting pre-Sleep snapshot
    if why: raise Refused(why)
    why = rnc.rollback_problem(Path(run['run_dir']))   # rollback.py: never release on a half-done rollback
    if why: raise Refused(why)
    files = {}; new_only = set()
    if new_plan is not None: files[plan_rel] = new_plan; new_only.add(plan_rel)
    files[RUN_FILE] = run_bytes(run2)
    if st2 != st: files[SETTINGS_FILE] = (json.dumps(st2, indent=2, ensure_ascii=False) + ('\n' if raw.endswith(b'\n') else '')).encode()
    files[mra.MANIFEST] = mra.manifest_bytes(E, REPO, overrides=files)
    report.update(sha256=run2['curriculum_sha256'], fair_share=fair, share_mode=st2['share_mode'], stop_share=st2['stop_share'],
                  space_share=st2['space_share'], files=list(files))
    return files, report, new_only


def publish(files, new_only):
    """A release may write only the run file, the settings, the manifest and NEW plan files under plans/ (R2)."""
    if any(not (f.startswith(PLANS_DIR + '/') and f.count('/') == 3) for f in new_only): raise Refused('a new plan must be inside z111/curriculum/plans/')
    rj.publish(E, REPO, files, allowed={RUN_FILE, SETTINGS_FILE, mra.MANIFEST} | set(new_only), new_only=new_only)


def options(args, known):
    out, i = {}, 0
    while i < len(args):
        k = args[i]
        if k not in known or i + 1 >= len(args): raise Refused(__doc__)
        if k == '--exam': out.setdefault(k, []).append(args[i + 1])
        elif k in out: raise Refused(f'{k} given twice')
        else: out[k] = args[i + 1]
        i += 2
    return out


def main(args):
    with rj.Lock(E):
        done = rj.recover(E, REPO)
        if args == ['--recover']: print(done); return
        if done != 'clean': print('recovered an interrupted release first:', done)
        run = json.loads((REPO / RUN_FILE).read_text())
        if training(run): raise Refused('the run is training; stop it first')
        new_plan = None; rel = run.get('curriculum_file')
        if args[:1] == ['--use']:
            a = options(args, {'--use', '--as', '--note', '--exam'})
            if '--as' not in a: raise Refused(__doc__)
            if list(Path(run['run_dir']).glob('joint-*.json')): raise Refused('this run has saves: add lessons with continue_pack.py')
            rows = json.loads(Path(a['--use']).read_text()); rel = new_plan_path(a['--as'])
            try: sets, unused = cp.schedule(len(rows), [], a.get('--exam', []))
            except cp.CurriculumError as e: raise Refused(str(e))
            if unused: raise Refused(f'{len(unused)} --exam given that no completed set needs')
            run.update(lessons=len(rows), stop_at=len(rows), curriculum_file=rel, curriculum_sha256='', sets=sets,
                       growth_groups=[dict(group=1, start=1, end=len(rows), allowances=run['growth_groups'][0]['allowances'])],
                       curriculum_note=a.get('--note') or f'plan {rel} attached {time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}')
            new_plan = plan_bytes(rows)
        elif args:
            raise Refused(__doc__)
        else:
            if not rel: raise Refused('no plan is named in r12-run.json (unreleased template)')
            rows = json.loads((REPO / rel).read_text())
        files, report, new_only = build(run, rows, rel, new_plan)
        publish(files, new_only)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    try: main(sys.argv[1:])
    except (Refused, rj.ReleaseError) as e: raise SystemExit(f'release refused: {e}')
