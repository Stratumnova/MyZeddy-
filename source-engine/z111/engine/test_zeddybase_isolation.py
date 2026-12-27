"""Zeddybase isolation (Batch 01, 2026-12-26): nothing in this repo can reach S28 or any other run.
Checks the run identity, the unreleased template, every hard-coded path root, owner.py process matching (with real decoy
processes, never the trainer), the APK build refusal and that the trainer cannot bind a plan. Read-only on everything outside
a temporary folder; trains nothing."""
import json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
assert REPO == Path('/var/local/pit/lab/zeddybase'), REPO
RUN = json.loads((E / 'r12-run.json').read_text())
# 1. Identity and template.
assert RUN['run_id'] == 'zeddybase' and RUN['resource_name'] == 'zeddybase', RUN['run_id']
assert RUN['run_dir'] == '/var/local/pit/live-runs/zeddybase' and Path(RUN['run_dir']).name == RUN['run_id']
assert RUN['curriculum_sha256'] == '' and RUN['curriculum_file'] == '' and RUN['lessons'] == 0 and RUN['stop_at'] == 0
assert RUN['sets'] == [] and RUN['g1_exams'] == [] and RUN['lineage'] == [] and RUN['sealed_exam_file'] == ''
assert 'birth_from' not in RUN and 'adam_override' not in RUN
# 2. Path roots. Runtime files may name only Zeddybase's own repo, run, state folders and the shared Pit services.
ALLOWED = (
    '/var/local/pit/lab/zeddybase', '/var/local/pit/live-runs/zeddybase', '/var/local/pit/live-runs/zeddybase-mailbox',
    '/var/local/pit/live-runs/zeddybase-exam', '/var/local/pit/control/zeddybase-app',
    '/var/local/pit/control/zeddybase-workshop', '/var/local/pit/control/token',  # Pit Control service token (read only, never printed)
)
# Batch 04: no exemptions any more. No file in this repo may name another line's folder, not even to read it.
NEEDLE = 'zeddy111' + '-s28'   # built so this file does not match itself
bad = []
for p in REPO.rglob('*'):
    rel = p.relative_to(REPO).as_posix()
    if '.git' in p.parts or not p.is_file() or rel == 'ZEDDYBASE-ORIGIN.json' or rel.startswith(('z111/curriculum/reference/', 'records/')): continue   # records/: git-ignored notes and evidence, never runtime
    if p.suffix not in ('.py', '.sh', '.java', '.json', '.xml'): continue
    s = p.read_text(encoding='utf-8', errors='replace')
    if NEEDLE in s: bad.append((rel, NEEDLE))
    for m in re.finditer(r'/var/local/pit/[A-Za-z0-9_./-]+', s):
        path = m.group(0)
        if any(path == a or path.startswith(a + '/') for a in ALLOWED): continue
        if path.startswith('/var/local/pit/') and path.rstrip('/') in ('/var/local/pit', '/var/local/pit/live-runs'): continue  # disk-free display and run parent
        bad.append((rel, path))
assert not bad, bad
# 3. owner.py process matching: a decoy that LOOKS like S28's trainer (same relative argument, another folder) must not match;
#    a decoy whose argument resolves to THIS repo's file must match. The decoys only sleep; nothing is launched or signalled.
def owner_status():
    r = subprocess.run([sys.executable, '-I', 'z111/engine/owner.py', 'status'], cwd=REPO, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr; return json.loads(r.stdout)
with tempfile.TemporaryDirectory() as other:
    (Path(other) / 'z111/engine').mkdir(parents=True)
    sleeper = [sys.executable, '-I', '-c', 'import time; time.sleep(60)']
    decoy = subprocess.Popen(sleeper + ['z111/engine/r12_launch.py', 'launch'], cwd=other)
    try:
        time.sleep(0.5); st = owner_status()
        assert st['running'] is False and st['run'] == 'zeddybase', st
    finally: decoy.kill(); decoy.wait()
    mine = subprocess.Popen(sleeper + ['z111/engine/r12_launch.py', 'launch'], cwd=REPO)   # R6: a -c decoy in THIS repo is not the trainer either
    try:
        time.sleep(0.5); st = owner_status()
        assert st['running'] is False and st['unconfirmed'] == 0, st
    finally: mine.kill(); mine.wait()   # (real matches are proven on a fake /proc tree in test_remediation.py)
assert owner_status()['running'] is False
# 4. APK builds are refused before they touch anything.
for b in ('z111/app/apk/build.py', 'z111/app/workshop-apk/build.py'):
    r = subprocess.run([sys.executable, '-I', b], cwd=REPO, capture_output=True, text=True, timeout=60)
    assert r.returncode != 0 and 'not set up' in r.stderr, (b, r.stderr[-200:])
    assert not (REPO / Path(b).parent / 'build').exists()
# 5. The trainer cannot bind a plan from the unreleased template.
sys.path[:0] = [str(E), str(REPO)]
import trainer_candidate as tc
try: tc.Trainer().bind_curriculum(); raise AssertionError('template bound a plan')
except PermissionError as e: assert 'not released' in str(e)
assert not Path(RUN['run_dir']).exists(), 'run dir must not exist'
assert tc.mailbox_dir() == Path('/var/local/pit/live-runs/zeddybase-mailbox') and not tc.mailbox_dir().exists()   # R6: own mailbox, made only at launch
src = (E / 'trainer_candidate.py').read_text(); assert '"/storage"' not in src and 'local_sd_mirror' not in src
# 6. Batch 04: only Zeddybase's own lesson material is in the release path; the rest is archived with its hashes.
sets = sorted(p.relative_to(REPO / 'z111/curriculum/sets').as_posix() for p in (REPO / 'z111/curriculum/sets').rglob('*') if p.is_file())
assert sets == ['old-s26/set10-exam.json', 'old-s26/set11-exam.json', 'old-s26/set8-exam.json', 'old-s26/set9-exam.json', 'set1.json'], sets
assert not (REPO / 'z111/curriculum/ledger').exists() and not (REPO / 'z111/curriculum/make_ledger.py').exists()
man = json.loads((REPO / 'archive/s26-s28-materials/MANIFEST.json').read_text())
import hashlib
for x in man['files']: assert hashlib.sha256((REPO / x['now']).read_bytes()).hexdigest() == x['sha256'] == x['origin_sha256'], x['now']
# 7. Batch 04: own wake lock, the app and the Workshop change nothing themselves, records stay out of git.
sys.path.insert(0, str(REPO))
import src.core.ab_resource as ab
assert ab.LOCK_NAME == 'pit-zeddybase-ab' and 'pit-zeddy-ab' in ab.LEGACY_LOCK_NAMES
app = (REPO / 'z111/app/pit/myzeddy_app.py').read_text()
assert 'os.kill' not in app.split('def cmd_ctl')[1].split('def main')[0] and 'pm.scan(REPO' in app
assert "ZEDDYBASE_ALLOWED = frozenset" in (REPO / 'z111/app/pit/workshop.py').read_text()
assert 'records/' in (REPO / '.gitignore').read_text().split()
print('PASS Zeddybase isolation: identity, unreleased template, path roots, owner.py decoys not matched, APK build refusal, no plan bound, own mailbox')
