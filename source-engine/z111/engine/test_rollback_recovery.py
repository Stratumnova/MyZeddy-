"""rollback.py recovery hardening (GPT audit of 025858c, 2026-12-27). Hand-built saves only: the step counter is set by hand at
25-lesson boundaries, no lesson is ever given, nothing is launched or signalled; everything happens in a throwaway sandbox.
Every refusal is checked to leave every file exactly as it was (no partial restore)."""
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
def tool(t, *a, check=False, cwd=None):
    r = subprocess.run([sys.executable, '-I', *a], cwd=cwd or t / 'z111/engine', capture_output=True, text=True, timeout=300)
    if check: assert r.returncode == 0, (a, r.stdout, r.stderr)
    return r
def py(t, code):
    return subprocess.run([sys.executable, '-I', '-c', 'import sys;sys.path[:0]=[".","../.."]\n' + code], cwd=t / 'z111/engine', capture_output=True, text=True, timeout=300)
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
for s in STEPS:
    t.meta["step"]=s;t.meta["absolute_lesson_step"]=s;t.opt.step=s;t.meta["mailbox_report"]=dict(step=s)
    p=t.save(root,p)
print("SAVED",rc.joint_steps(root))
'''
def saves(t, steps): r = py(t, SAVES.replace('STEPS', repr(list(steps)))); assert 'SAVED' in r.stdout, r.stdout + r.stderr
def tree(*dirs):
    out = {}
    for d in dirs:
        for p in Path(d).rglob('*') if Path(d).exists() else []:
            if '__pycache__' in p.parts: continue
            if p.is_symlink(): out[str(p)] = 'link:' + os.readlink(p)
            elif p.is_file() and p.name != '.writer.lock' and not p.name.startswith('.release'): out[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out
def canon(x): return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()

# --- fixture: a released 200-lesson plan, saves 0..150, an exam result, tracker records ------------------------------------
t = mktmp(); (t / 'z111').mkdir()
shutil.copytree(E, t / 'z111/engine', ignore=shutil.ignore_patterns('__pycache__', '.release*'))
shutil.copytree(REPO / 'src', t / 'src', ignore=shutil.ignore_patterns('__pycache__'))
(t / 'z111/curriculum/plans').mkdir(parents=True); shutil.copy(REPO / cp.ACCEPTED_FILE, t / cp.ACCEPTED_FILE)
(t / 'z111/exam/sets').mkdir(parents=True)
for f in ('exam_g1.py', 'exam_admin.py'): shutil.copy(REPO / 'z111/exam' / f, t / 'z111/exam' / f)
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
(ex / 'exam-g1-00100.json').write_text('{}'); (ex / 'exam-g1-00100.md').write_text('# exam'); (ex / 'exam-watch.log').write_text('log\n')
for s in range(25, 175, 25): (trk / f'tracker-{s:05d}.md').write_text(f'# tracker {s}')
(rd / 'rollback-history.json').write_bytes(b'[ ]\n')   # an existing history in an unusual format: restored byte for byte on undo
arch = t / 'runs/sbx-rollbacks'
ALL = (rd, ex, t / 'records', arch, t / 'z111')
ROOTS = dict(run=rd, exam=ex, records=t / 'records')
BASE = tree(rd, ex, t / 'records')   # the pre-rollback state of the run, exam and records folders

def interrupted(fault='moving'):
    code, p = rb(t, 'plan', '50'); assert code == 0, p
    r = py(t, f'import rollback as rb\ntry:rb.apply(50,"{p["digest"]}",_fault="{fault}")\nexcept RuntimeError as e:print("FAULT",e)')
    assert f'FAULT test fault at {fault}' in r.stdout, r.stdout + r.stderr
    return p['plan'], arch / p['plan']['archive_id']
def refused_untouched(msg):
    before = tree(*ALL); code, x = rb(t, 'recover')
    assert code == 2 and msg in x['refused'], (msg, x)
    assert tree(*ALL) == before, sorted(set(tree(*ALL).items()) ^ set(before.items()))[:6]
def recovered():
    code, x = rb(t, 'recover'); assert code == 0 and len(x['undone']) == 1, x
    assert tree(rd, ex, t / 'records') == BASE, sorted(set(tree(rd, ex, t / 'records').items()) ^ set(BASE.items()))[:6]
    assert (rd / 'rollback-history.json').read_bytes() == b'[ ]\n'
    return x

# --- 1. every move is checked before anything is restored ----------------------------------------------------------------
plan, ad = interrupted('moving')                       # the first file moved, the rest still in place
first = plan['moves'][0]; second = plan['moves'][1]
moved = ad / first['area'] / first['rel']; keep = moved.read_bytes()
moved.rename(t / 'lost')                               # missing on BOTH sides
refused_untouched('missing in both places')
(t / 'lost').rename(moved)
src2 = ROOTS[second['area']] / second['rel']; b2 = src2.read_bytes(); src2.write_bytes(b2 + b'!')   # corrupt source-only file
refused_untouched('(in place) does not match its recorded digest')
src2.write_bytes(b2)
shutil.copy(moved, ROOTS[first['area']] / first['rel'])  # present on both sides
refused_untouched('exists in both places'); (ROOTS[first['area']] / first['rel']).unlink()
moved.write_bytes(keep + b'x')                         # archived copy damaged
refused_untouched('(in the archive) does not match its recorded digest'); moved.write_bytes(keep)
(rd / 'rollback-history.json').write_bytes(b'[{"other": 1}]\n')   # history neither before nor after
refused_untouched('neither the recorded before nor after'); (rd / 'rollback-history.json').write_bytes(b'[ ]\n')
x = recovered()
done.append('recover prevalidates every move before restoring any: missing on both sides, a corrupt not-yet-moved file, a file on both sides, a damaged archived copy and a foreign history all refuse with every byte unchanged; then the exact restore')

# --- 2. forged, foreign or damaged journals never move anything ----------------------------------------------------------
plan, ad = interrupted('moving'); jf = ad / 'JOURNAL.json'; orig = jf.read_bytes(); J = json.loads(orig)
def forged(edit, msg, resign=True):
    j = json.loads(orig); edit(j)
    if resign: j['digest'] = hashlib.sha256(canon(j['plan'])).hexdigest()
    jf.write_text(json.dumps(j)); refused_untouched(msg); jf.write_bytes(orig)
forged(lambda j: j['plan']['moves'].append(dict(area='run', rel='../../z111/engine/owner.py', sha='0' * 64)), 'not a path this tool archives')
forged(lambda j: j['plan']['moves'].append(dict(area='records', rel='audit/exchange/x-00175.md', sha='0' * 64)), 'not a path this tool archives')
forged(lambda j: j['plan']['moves'].append(dict(area='run', rel='r12-run.json', sha='0' * 64)), 'not a path this tool archives')
forged(lambda j: j['plan']['moves'].append(dict(j['plan']['moves'][0])), 'listed twice')
forged(lambda j: j['plan'].update(run_id='another-run'), 'is for run')
forged(lambda j: j['plan'].update(target=25), 'does not match its digest', resign=False)
forged(lambda j: j['plan'].update(archive_id='rb-00150-to-00050-000000000000-09'), 'archive id does not match')
forged(lambda j: j.update(history_before='[1]\n'), 'history_before does not match')
forged(lambda j: j.update(kind='other'), 'not a journal this tool wrote')
jf.write_text('{not json'); refused_untouched('not a journal this tool wrote'); jf.write_bytes(orig)
recovered()
done.append('a forged or damaged journal (escaping path, an audit record, an engine file, a duplicate entry, another run, a changed plan, a wrong archive id, altered history bytes, a foreign or unreadable journal) refuses with every byte unchanged')

# --- 3. an interrupted recovery is finished by running recover again -------------------------------------------------------
for f_ in ('restoring', 'restored'):
    plan, ad = interrupted('history')
    r = py(t, f'import rollback as rb\ntry:rb.recover(_fault="{f_}")\nexcept RuntimeError as e:print("FAULT",e)'); assert f'FAULT test fault at {f_}' in r.stdout, r.stdout + r.stderr
    assert json.loads((ad / 'JOURNAL.json').read_text())['state'] == 'prepared'
    recovered()
done.append('a recovery interrupted while restoring, or after restoring and before marking undone, is finished by recover: same exact state, history byte for byte')

# --- 4. interrupted preparation: archive folder, no journal ---------------------------------------------------------------
before = tree(rd, ex, t / 'records')
code, p = rb(t, 'plan', '50')
r = py(t, f'import rollback as rb\ntry:rb.apply(50,"{p["digest"]}",_fault="mkdir")\nexcept RuntimeError as e:print("FAULT",e)'); assert 'FAULT' in r.stdout, r.stdout + r.stderr
pd = arch / p['plan']['archive_id']; assert pd.is_dir() and not (pd / 'JOURNAL.json').exists() and tree(rd, ex, t / 'records') == before
code, x = rb(t, 'plan', '50'); assert code == 3 and x['recover_first'], x
r = py(t, 'import trainer_candidate as tc\ntry:tc.preflight(tc.RUN["run_dir"])\nexcept PermissionError as e:print("REFUSED",e)'); assert 'REFUSED an unfinished rollback' in r.stdout and 'preparing' in r.stdout, r.stdout + r.stderr
(pd / 'stray.txt').write_text('x'); refused_untouched('files but no journal'); (pd / 'stray.txt').unlink()
code, x = rb(t, 'recover'); assert code == 0 and x['abandoned'] == [pd.name] and x['undone'] == [], x
assert json.loads((pd / 'JOURNAL.json').read_text())['state'] == 'abandoned' and tree(rd, ex, t / 'records') == before
code, p2 = rb(t, 'plan', '50'); assert code == 0 and p2['plan']['archive_id'] != p['plan']['archive_id'], p2
done.append('a crash after creating the archive folder and before the durable journal: nothing moved; plan, trainer and owner refuse; recover marks it abandoned (kept), the next plan takes the next id')

# --- 5. owner, catalog, release and continue refuse every mutation while a rollback is unfinished -------------------------
plan, ad = interrupted('moved'); snap = tree(*ALL)
for args in (('owner.py', 'set', 'stop_share', '0.4'), ('owner.py', 'stop-at', '200'), ('owner.py', 'prune'), ('owner.py', 'presleep', 'on'),
             ('owner.py', 'start'), ('owner.py', 'sleep'), ('owner.py', 'grow', '50'), ('owner.py', 'watch', 'add', 'i:1:1'), ('release_curriculum.py',)):
    r = tool(t, *args); assert r.returncode != 0 and 'unfinished rollback' in (r.stderr + r.stdout), (args, r.stdout, r.stderr)
(t / 'pack.json').write_text(json.dumps([['1b-solo', chr(0x5e00 + i), chr(0x5e00 + i)] for i in range(25)]))
r = tool(t, 'continue_pack.py', str(t / 'pack.json'), 'p2'); assert r.returncode != 0 and 'unfinished rollback' in r.stderr, r.stderr
(t / 'staged-exam.json').write_text(json.dumps(dict(packet='new', items=[dict(prompt='another sealed q', answer='y', subject='s')])))
r = tool(t, 'exam_catalog.py', 'add', str(t / 'staged-exam.json'), '--as', 'new2-exam.json'); assert r.returncode != 0 and 'unfinished rollback' in (r.stderr + r.stdout), r.stderr
r = tool(t, 'owner.py', 'status'); assert r.returncode == 0, r.stderr
assert tree(*ALL) == snap, sorted(set(tree(*ALL).items()) ^ set(snap.items()))[:6]
recovered()
done.append('while a rollback is unfinished: owner set/stop-at/prune/presleep/start/sleep/grow/watch, release, continue_pack and exam_catalog add all refuse, every byte unchanged; status still answers')

# --- 6. locks, symlinks, a second identical rollback -----------------------------------------------------------------------
code, p = rb(t, 'plan', '50')
holder = subprocess.Popen([sys.executable, '-I', '-c', 'import sys,time;sys.path.insert(0,sys.argv[1]);import release_journal as rj;l=rj.Lock(sys.argv[1],shared=True).__enter__();print("HELD",flush=True);time.sleep(30)', str(t / 'z111/engine')], stdout=subprocess.PIPE, text=True)
assert holder.stdout.readline().strip() == 'HELD'          # an exam administration holds the release lock shared
s0 = tree(*ALL); code, x = rb(t, 'apply', '50', '--approval', p['digest']); holder.kill(); holder.wait()
assert code == 2 and 'release lock' in x['refused'] and tree(*ALL) == s0, x
plan, ad = interrupted('moving')
holder = subprocess.Popen([sys.executable, '-I', '-c', 'import fcntl,sys,time;f=open(sys.argv[1],"a");fcntl.flock(f,fcntl.LOCK_EX);print("HELD",flush=True);time.sleep(30)', str(rd / '.writer.lock')], stdout=subprocess.PIPE, text=True)
assert holder.stdout.readline().strip() == 'HELD'
refused_untouched('writer lock is held'); holder.kill(); holder.wait()
recovered()
for make, msg in ((lambda: os.symlink(trk / 'tracker-00150.md', trk / 'tracker-00175.md'), 'symlink under records'),
                  (lambda: os.symlink(t / 'z111', t / 'records/linked'), 'records/linked: a symlink'),
                  (lambda: os.symlink(rd / 'joint-00150.json', ex / 'exam-g1-00200.json'), 'exam/exam-g1-00200.json: a symlink')):
    make(); s0 = tree(*ALL); code, x = rb(t, 'plan', '50')
    assert code == 2 and msg in x['refused'] and tree(*ALL) == s0, (msg, x)
    for q in (trk / 'tracker-00175.md', t / 'records/linked', ex / 'exam-g1-00200.json'):
        if q.is_symlink(): q.unlink()
ids = sorted(d.name for d in arch.iterdir())
code, p = rb(t, 'plan', '50'); code, x = rb(t, 'apply', '50', '--approval', p['digest']); assert code == 0, x
assert int(x['archive_id'][-2:]) == len(ids) + 1 and sorted(d.name for d in arch.iterdir()) == sorted(ids + [x['archive_id']])
h = json.loads((rd / 'rollback-history.json').read_text()); assert len(h) == 1 and h[0]['archive'] == x['archive_id']
done.append('apply refuses while an exam administration holds the release lock; recover refuses while the writer lock is held; a symlinked record, records folder or exam result refuses the plan; after several undone attempts the identical rollback commits under the next number with every earlier archive kept')

# --- 7. rule 5a after a rollback to save 0 ----------------------------------------------------------------------------------
code, p = rb(t, 'plan', '0'); code, x = rb(t, 'apply', '0', '--approval', p['digest']); assert code == 0, x
r = tool(t, 'continue_pack.py', str(t / 'pack.json'), 'p3'); assert r.returncode != 0 and 'next seed' in r.stderr and 'rule 5a' in r.stderr, r.stderr
done.append('after a rollback to save 0, continue_pack refuses to change the established lessons on the same seed (rule 5a: the next seed is Zed\'s decision)')

import proc_match as pm
assert pm.scan(t, 'z111/engine/r12_launch.py', 'python') == ({}, []), 'something was launched'
for d in done: print('PASS', d)
print(f'{len(done)} checks passed')
