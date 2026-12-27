"""Sealed exam catalog, owner tool (Zeddybase Batch 01 remediation R3). z111/exam/sealed-catalog.json lists every sealed exam
file in the repo with its sha256. Releases check lessons and accepted answers against ALL of them; the trainer and exam_g1
refuse if a catalogued exam changed or an uncatalogued exam file exists. Changing the catalog means the next release locks it
again (the trainer refuses a run released against another catalog).
  python3 -I exam_catalog.py check            verify the catalog (counts only)
  python3 -I exam_catalog.py init             create it from every sealed exam file now in the repo (only if it does not exist)
  python3 -I exam_catalog.py add STAGED --as NAME-exam.json
                                              add a new sealed exam on Zed's order (Batch 04, C1): STAGED is a file OUTSIDE
                                              z111/exam and z111/curriculum (a file there counts as a sealed exam at once);
                                              z111/exam/sets/NAME-exam.json and the catalog are then written together as one
                                              recoverable release. The next release_curriculum.py (a re-release) locks the
                                              new catalog for the trainer.
Writes go through the release journal under the release lock: refused while a trainer runs or while a pre-Sleep snapshot
waits (its plan and catalog are bound to it). Never prints exam text."""
import hashlib, json, re, sys, time
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path.insert(0, str(E))
import curriculum_policy as cp, release_journal as rj


def catalog_bytes(entries):
    d = dict(policy=('Every sealed exam file of this repo with its sha256 (Zeddybase Batch 01, R3). Lessons and accepted answers may never use '
                     'a question of any listed exam. Exams join only on Zed\'s order (exam_catalog.py add). Answers may overlap.'),
             exams=entries)
    return (json.dumps(d, indent=1, ensure_ascii=False) + '\n').encode()


def main(args):
    if args == ['check']:
        qs, listed, h = cp.load_catalog(REPO); print(json.dumps(dict(ok=True, exams=len(listed), questions=len(qs), sha256=h))); return
    with rj.Lock(E):
        done = rj.recover(E, REPO)
        if done != 'clean': print('recovered an interrupted release first:', done)
        cf = REPO / cp.CATALOG_FILE; stamp = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())
        if args == ['init']:
            if cf.exists(): raise SystemExit('the catalog already exists: use add')
            files = sorted({p.relative_to(REPO).as_posix() for g in cp.EXAM_GLOBS for p in REPO.glob(g) if p.is_file()})
            for f in files: cp._items((REPO / f).read_bytes(), f)
            entries = [dict(file=f, sha256=hashlib.sha256((REPO / f).read_bytes()).hexdigest(), added=stamp, added_by='Zed (Batch 01 R3: inherited)')
                       for f in files]
            files = {cp.CATALOG_FILE: catalog_bytes(entries)}; new_only = ()
        elif len(args) == 4 and args[0] == 'add' and args[2] == '--as':
            src, name = Path(args[1]), args[3]
            if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{0,60}-exam\.json', name) or '..' in name:
                raise SystemExit('--as: a new file name like set2-exam.json (lower-case letters, digits, dot, dash, underscore; ending -exam.json)')
            if src.is_symlink() or not src.is_file(): raise SystemExit('the staged exam must be a regular file (no symlink)')
            sp_ = src.resolve()
            for root in ('z111/exam', 'z111/curriculum'):
                if str(sp_).startswith(str((REPO / root).resolve()) + '/'):
                    raise SystemExit('stage the new exam outside z111/exam and z111/curriculum: a file there counts as a sealed exam at once')
            f = f'z111/exam/sets/{name}'
            if (REPO / f).exists() or (REPO / f).is_symlink(): raise SystemExit(f'{f} already exists: a sealed exam is never replaced')
            run = json.loads((E / 'r12-run.json').read_text())
            import run_control as rnc   # Batch 04 (C1): under the lock, before any file is written
            why = rnc.waiting_problem(Path(run['run_dir'])) or rnc.rollback_problem(Path(run['run_dir']))   # 2026-12-27: and no half-done rollback
            if why: raise SystemExit(why)
            qs, listed, _ = cp.load_catalog(REPO)   # everything already there must be in order
            data = sp_.read_bytes()
            new_qs = cp._items(data, f)
            why = cp.schema_problem(data, f)   # Batch 02: a new exam must be complete (prompt, answer, subject)
            if why: raise SystemExit(why)
            if run.get('curriculum_file'):
                taught = {r[1] for r in json.loads((REPO / run['curriculum_file']).read_text())}
                n = len(new_qs & taught)
                if n: raise SystemExit(f'{n} question(s) of this exam are lessons of the released plan; refused')
            entries = json.loads(cf.read_text())['exams'] + [dict(file=f, sha256=hashlib.sha256(data).hexdigest(), added=stamp, added_by='Zed')]
            files = {f: data, cp.CATALOG_FILE: catalog_bytes(entries)}; new_only = (f,)
        elif args[:1] == ['add']:
            raise SystemExit('usage (Batch 04): exam_catalog.py add STAGED --as NAME-exam.json, with STAGED outside z111/exam and z111/curriculum; '
                             'an exam file written straight into z111/exam/sets is never adopted')
        else:
            raise SystemExit(__doc__)
        rj.publish(E, REPO, files, allowed=set(files), new_only=set(new_only))
        qs, listed, h = cp.load_catalog(REPO)
    print(json.dumps(dict(ok=True, exams=len(listed), questions=len(qs), sha256=h)))


if __name__ == '__main__':
    try: main(sys.argv[1:])
    except (cp.CurriculumError, rj.ReleaseError) as e: raise SystemExit(f'catalog refused: {e}')
