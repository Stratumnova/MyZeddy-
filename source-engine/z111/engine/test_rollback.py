"""rollback.py fixtures (owner request 2026-12-26). Valid saves are written with the trainer's own save path but WITHOUT any
lesson: the step counter is set by hand at 25-lesson boundaries (handcrafted metadata). Nothing trains, nothing is launched,
nothing is signalled; everything happens in a throwaway sandbox."""
import atexit, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path[:0] = [str(E), str(REPO)]
import curriculum_policy as cp
_tmp = []
def mktmp():
    d = tempfile.mkdtemp(prefix='zb-test-', dir='/tmp'); _tmp.append(d); return Path(d)
atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _tmp])
done = []; EXAM = 'z111/exam/sets/sbx-exam.json'
def tool(t, *a, check=False):
    r = subprocess.run([sys.executable, '-I', *a], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=300)
    if check: assert r.returncode == 0, (a, r.stdout, r.stderr)
    return r
def py(t, code):
    r = subprocess.run([sys.executable, '-I', '-c', 'import sys;sys.path[:0]=[".","../.."]\n' + code], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=300)
    return r
def rb(t, *a):
    r = tool(t, 'rollback.py', *a); return r.returncode, json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else r.stderr
SAVES = '''import trainer_candidate as tc,json,hashlib
from pathlib import Path
root=Path(tc.RUN["run_dir"]);root.mkdir(parents=True,exist_ok=True)
import run_control as rc
if rc.joint_steps(root):
    t,p=tc.Trainer.resume(root);t.bind_curriculum()
else:
    t=tc.Trainer();t.bind_curriculum();p=t.save(root)
row=dict(amount=50,approval=1,checkpoint_sha256="x",group=1,requested=50,run_id=root.name,step=50)
for s in STEPS:
    t.meta["step"]=s;t.meta["absolute_lesson_step"]=s;t.opt.step=s;t.meta["mailbox_report"]=dict(step=s)
    if s>=50:t.meta["growth_policy"]=dict(group=1,approved=1,approval_ledger={"1":hashlib.sha256(json.dumps(row,sort_keys=True,separators=(",",":")).encode()).hexdigest()})
    p=t.save(root,p)
print("SAVED",rc.joint_steps(root))
'''
def saves(t, steps): r = py(t, SAVES.replace('STEPS', repr(list(steps)))); assert 'SAVED' in r.stdout, r.stdout + r.stderr
def tree(*dirs):
    out = {}
    for d in dirs:
        for p in Path(d).rglob('*') if Path(d).exists() else []:
            if p.is_file() and p.name != '.writer.lock': out[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out

# --- fixture: a released 200-lesson plan, saves 0..150, exam results, tracker records, growth approvals ------------------
t = mktmp(); (t / 'z111').mkdir()
shutil.copytree(E, t / 'z111/engine', ignore=shutil.ignore_patterns('__pycache__', '.release*'))
shutil.copytree(REPO / 'src', t / 'src', ignore=shutil.ignore_patterns('__pycache__'))
(t / 'z111/curriculum/plans').mkdir(parents=True); shutil.copy(REPO / cp.ACCEPTED_FILE, t / cp.ACCEPTED_FILE)
(t / 'z111/exam/sets').mkdir(parents=True); shutil.copy(REPO / 'z111/exam/exam_g1.py', t / 'z111/exam/exam_g1.py'); shutil.copy(REPO / 'z111/exam/exam_admin.py', t / 'z111/exam/exam_admin.py')
(t / EXAM).write_text(json.dumps(dict(packet='sbx', items=[dict(prompt='sbx-only exam question', answer='x', subject='s')])))
tool(t, 'exam_catalog.py', 'init', check=True)
run = json.loads((E / 'r12-run.json').read_text())
run.update(run_id='sbx', run_dir=str(t / 'runs/sbx'), resource_name='sbx', lessons=0, stop_at=0, curriculum_file='', sets=[], g1_exams=[])
(t / 'z111/engine/r12-run.json').write_text(json.dumps(run, indent=2))
st = json.loads((E / 'z111-settings.json').read_text()); st.update(share_mode='owner', stop_share=0.5, space_share=0.25)
(t / 'z111/engine/z111-settings.json').write_text(json.dumps(st, indent=2) + '\n')
tool(t, 'make_release_audit.py', check=True); (t / 'runs').mkdir()
(t / 'staged.json').write_text(json.dumps([['1b-solo', chr(0x4e00 + i), chr(0x4e00 + i)] for i in range(200)]))
tool(t, 'release_curriculum.py', '--use', str(t / 'staged.json'), '--as', 'p1.json', '--exam', EXAM, '--exam', EXAM, check=True)
saves(t, range(25, 175, 25))
rd = t / 'runs/sbx'; ex = t / 'runs/sbx-exam'; ex.mkdir(); trk = t / 'records/tracker'; trk.mkdir(parents=True)
for s in (100,): (ex / f'exam-g1-{s:05d}.json').write_text('{}'); (ex / f'exam-g1-{s:05d}.md').write_text('# exam')
(ex / 'exam-watch.log').write_text('log\n')
for s in range(25, 175, 25): (trk / f'tracker-{s:05d}.md').write_text(f'# tracker {s}')
(trk / 'tracker.jsonl').write_text('{}\n')
row1 = dict(amount=50, approval=1, checkpoint_sha256='x', group=1, requested=50, run_id='sbx', step=50)
(rd / 'approval-1-1.json').write_text(json.dumps(row1, sort_keys=True, separators=(',', ':')))
(rd / 'approval-1-2.json').write_text(json.dumps(dict(row1, approval=2, step=125), sort_keys=True, separators=(',', ':')))
(rd / 'presleep-done-00100.json').write_text('{}'); (rd / 'sleep-xray.jsonl').write_text('{}\n')
ALL = (rd, ex, t / 'records', t / 'runs/sbx-rollbacks')
r = py(t, 'import trainer_candidate as tc,owner_pause_candidate as op;from pathlib import Path\nt,p=tc.Trainer.resume(Path(tc.RUN["run_dir"]));op.validate_journal(t,Path(tc.RUN["run_dir"]),"sbx");print("RESUMES",t.meta["step"])')
assert 'RESUMES 150' in r.stdout, r.stdout + r.stderr

# --- list and plan are read-only ------------------------------------------------------------------------------------------
before = tree(*ALL)
code, x = rb(t, 'list'); assert code == 0 and x['tip'] == 150 and [s['step'] for s in x['saves']] == list(range(0, 175, 25)) and not x['saves'][-1]['candidate'] and 'plan STEP checks every blocker' in x['note']
code, p = rb(t, 'plan', '50'); assert code == 0, p
pl = p['plan']; names = sorted(Path(m['rel']).name for m in pl['moves'])
want = sorted([f'{k}-{s:05d}.{e}' for s in (75, 100, 125, 150) for k, e in (('joint', 'json'), ('neural', 'npz'), ('governance', 'json'))]
              + ['approval-1-2.json', 'presleep-done-00100.json', 'exam-g1-00100.json', 'exam-g1-00100.md'] + [f'tracker-{s:05d}.md' for s in (75, 100, 125, 150)])
assert names == want, (names, want)
assert pl['lessons_lost_from_active_path'] == 100 and pl['sleeps_after_target'] == [100] and 'same seed' in pl['seed_note'] and tree(*ALL) == before
code, p0 = rb(t, 'plan', '0'); assert code == 0 and 'next seed' in p0['plan']['seed_note'] and 'approval-1-1.json' in [Path(m['rel']).name for m in p0['plan']['moves']]
for bad in ('150', '60', '175'):
    code, x = rb(t, 'plan', bad); assert code == 2 and x['ok'] is False, (bad, x)
done.append('list and plan are read-only: plan 50 moves exactly saves 75-150, the later exam results and trackers, the later growth approval and done-file; 0 notes the seed rule; tip, off-boundary and unknown steps refused')

# --- refusals: nothing changes --------------------------------------------------------------------------------------------
dg = p['digest']
code, x = rb(t, 'apply', '50', '--approval', '0' * 64); assert code == 2 and 'does not match the current plan' in x['refused'] and tree(*ALL) == before
for name, body, msg in (('owner-stop.json', '{}', 'stop request'), ('owner-pause.json', '{}', 'growth pause'), ('presleep-00175.json', '{}', 'pre-Sleep'),
                        ('mystery.txt', 'x', 'does not know'), ('owner-boundary-prune.json', json.dumps(dict(step=150)), 'not been applied')):
    (rd / name).write_text(body); code, x = rb(t, 'plan', '50'); (rd / name).unlink()
    assert code == 2 and msg in x['refused'], (name, x)
g = rd / 'governance-00075.json'; keep = g.read_bytes(); g.write_bytes(keep + b' ')
code, x = rb(t, 'plan', '50'); g.write_bytes(keep); assert code == 2 and 'never re-seals' in x['refused'], x
(trk / 'tracker-00175.md').write_text('new'); code, x = rb(t, 'apply', '50', '--approval', dg); (trk / 'tracker-00175.md').unlink()
assert code == 2 and 'does not match the current plan' in x['refused'], x                       # the state changed after the plan
holder = subprocess.Popen([sys.executable, '-I', '-c', 'import fcntl,sys,time;f=open(sys.argv[1],"a");fcntl.flock(f,fcntl.LOCK_EX);print("HELD",flush=True);time.sleep(30)', str(rd / '.writer.lock')], stdout=subprocess.PIPE, text=True)
assert holder.stdout.readline().strip() == 'HELD'
code, x = rb(t, 'apply', '50', '--approval', dg); holder.kill(); holder.wait()
assert code == 2 and 'writer' in x['refused'] and tree(*ALL) == before, x
holder = subprocess.Popen([sys.executable, '-I', '-c', 'import sys,time;sys.path.insert(0,sys.argv[1]);import release_journal as rj;l=rj.Lock(sys.argv[1],shared=True).__enter__();print("HELD",flush=True);time.sleep(30)', str(t / 'z111/engine')], stdout=subprocess.PIPE, text=True)
assert holder.stdout.readline().strip() == 'HELD'
code, x = rb(t, 'apply', '50', '--approval', dg); holder.kill(); holder.wait()
assert code == 2 and 'release lock' in x['refused'] and tree(*ALL) == before, x
done.append('refused with nothing changed: wrong approval, a state change after the plan, a waiting stop/growth pause/pre-Sleep marker, an unknown file, an unapplied order, a tampered save, the writer lock or the release lock held (a running trainer)')

# --- an interrupted rollback blocks the trainer and releases, and recover undoes it exactly -----------------------------
for f_ in ('moving', 'history'):
    code, p_ = rb(t, 'plan', '50'); dg = p_['digest']   # the archive id (numbered) is part of the approved plan
    r = py(t, f'import rollback as rb\ntry:rb.apply(50,"{dg}",_fault="{f_}")\nexcept RuntimeError as e:print("FAULT",e)')
    assert f'FAULT test fault at {f_}' in r.stdout, r.stdout + r.stderr
    code, x = rb(t, 'plan', '50'); assert code == 3 and x['recover_first'], x
    r = py(t, 'import trainer_candidate as tc\ntry:tc.preflight(tc.RUN["run_dir"])\nexcept PermissionError as e:print("REFUSED",e)'); assert 'REFUSED an unfinished rollback' in r.stdout, r.stdout + r.stderr
    r = tool(t, 'release_curriculum.py'); assert r.returncode != 0 and 'unfinished rollback' in r.stderr, r.stderr
    code, x = rb(t, 'recover'); assert code == 0 and len(x['undone']) == 1, x
    now_ = {k: v for k, v in tree(*ALL).items() if '-rollbacks' not in k}
    assert now_ == before, sorted(set(now_) ^ set(before))
    arch = t / 'runs/sbx-rollbacks'; jd = json.loads((arch / x['undone'][0] / 'JOURNAL.json').read_text()); assert jd['state'] == 'undone'
    assert x['undone'][0].endswith('-0%d' % (1 + ('moving', 'history').index(f_)))   # 2026-12-27: no manual archive edits: the next id is numbered
done.append('a rollback interrupted while moving, or after writing the history, blocks the trainer and releases until rollback.py recover, which puts every file back byte for byte; the undone archives stay and the next identical rollback takes the next number')

# --- the real apply ---------------------------------------------------------------------------------------------------------
code, p = rb(t, 'plan', '50'); dg = p['digest']
code, x = rb(t, 'apply', '50', '--approval', dg); assert code == 0 and x['rolled_back_to'] == 50 and x['archived'] == len(want), x
arch = Path(x['archive'])
ROOTS = dict(run=rd, exam=ex, records=t / 'records')
assert x['archive_id'] == p['plan']['archive_id'] and x['archive_id'].endswith('-03')   # two undone archives kept before it
for m in p['plan']['moves']: assert not (ROOTS[m['area']] / m['rel']).exists() and hashlib.sha256((arch / m['area'] / m['rel']).read_bytes()).hexdigest() == m['sha']
assert sorted(int(n.stem.split('-')[1]) for n in rd.glob('joint-*.json')) == [0, 25, 50] and (rd / 'approval-1-1.json').exists()
assert (ex / 'exam-watch.log').exists() and (trk / 'tracker.jsonl').exists() and (trk / 'tracker-00050.md').exists()
h = json.loads((rd / 'rollback-history.json').read_text()); assert len(h) == 1 and h[0]['target'] == 50 and h[0]['from_tip'] == 150
r = py(t, 'import trainer_candidate as tc,owner_pause_candidate as op;from pathlib import Path\ntc.preflight(tc.RUN["run_dir"])\nt,p=tc.Trainer.resume(Path(tc.RUN["run_dir"]));op.validate_journal(t,Path(tc.RUN["run_dir"]),"sbx");t.bind_curriculum();print("RESUMES",t.meta["step"])')
assert 'RESUMES 50' in r.stdout, r.stdout + r.stderr
import proc_match as pm
assert pm.scan(t, 'z111/engine/r12_launch.py', 'python') == ({}, []), 'something was launched'
code, x = rb(t, 'status'); assert code == 0 and x['unfinished'] == [] and len(x['history']) == 1
done.append('apply: saves 75-150 and the later records are in the archive with their hashes, saves 0-50 untouched, history recorded; the run resumes from 50 and binds its plan; nothing was launched')

# --- a second branch, then a second rollback: both archives kept ------------------------------------------------------------
saves(t, (75, 100))
code, p = rb(t, 'plan', '25'); assert code == 0, p
code, x = rb(t, 'apply', '25', '--approval', p['digest']); assert code == 0, x
assert sum(json.loads(j.read_text())['state'] == 'committed' for j in (t / 'runs/sbx-rollbacks').glob('rb-*/JOURNAL.json')) == 2 and len(list((t / 'runs/sbx-rollbacks').glob('rb-*/JOURNAL.json'))) == 4 and len(json.loads((rd / 'rollback-history.json').read_text())) == 2
assert not (rd / 'approval-1-1.json').exists()                         # approval 1 was committed only from save 50 on: archived
r = py(t, 'import trainer_candidate as tc,owner_pause_candidate as op;from pathlib import Path\nt,p=tc.Trainer.resume(Path(tc.RUN["run_dir"]));op.validate_journal(t,Path(tc.RUN["run_dir"]),"sbx");print("RESUMES",t.meta["step"])')
assert 'RESUMES 25' in r.stdout, r.stdout + r.stderr
done.append('a later branch rolled back again: both archives and both history rows kept; the approval committed after save 25 moved with it; resumes from 25')

src = (E / 'rollback.py').read_text()
for bad in ('os.kill', 'signal.', 'subprocess', 'unlink(', 'rmtree', 'r12_launch.py launch'):
    if bad == 'unlink(': assert src.count('unlink(') == 1 and 'hist.unlink()' in src, 'only its own history file it created may be removed (on undo)'
    else: assert bad not in src, bad
done.append('rollback.py sends no signal, starts nothing, and removes nothing but the history file it created itself, on undo')
for d in done: print('PASS', d)
print(f'{len(done)} checks passed')
