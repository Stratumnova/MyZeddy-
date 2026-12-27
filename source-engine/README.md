# Zeddybase

The official clean Zeddy system from 2026-12-26 (Zed). Not born yet: no model, no plan, no lessons released.
Launch only on Zed's word, after the Zeddybase birth (seed, settings, birth certificate) is approved.

- Origin: an unchanged copy of the zeddy111 seed 28 source at a1259ec (`ZEDDYBASE-ORIGIN.json` lists every file with its
  S28 blob id and sha256, and what was left out and why). Nothing learned was carried over.
- Batch 01 corrections (see the commits and `records/audit` in S28): one stop/space share check (`share_policy.py`), release
  validation (`curriculum_policy.py`), recoverable releases (`release_journal.py`), exam administrations kept apart,
  isolation from S28 (own run id, run folder, app state folders, process matching by full path), updated rules.
- Batch 02 corrections: Sleep and maintenance records, newborn protection in every removal, settings roles, exam schemas.
- Batch 03 run control (`run_control.py`): stop_at enforced; `owner.py stop` stops right after the next committed save
  (`--now` = the old immediate stop, `--clear` = archive a leftover request); optional pre-Sleep pause (`owner.py presleep
  on`, `owner.py sleep` approves the waiting Sleep); refused starts make no folders; process matching by real path.
- Batch 04 separation: no file names another line; Set 1 only in the release path (the old sets archived with hashes);
  own wake lock, refuses to start while another line trains; the app and Workshop change nothing themselves (owner.py is
  the authority); pending-Sleep protections; records in `records/audit/exchange/`; a separate Zeddybase release kit.
- Rollback and exam evidence (2026-12-27): `z111/engine/rollback.py` (list / plan / apply / status / recover; durable,
  prevalidated, never deletes; rule 38) and `z111/exam/exam_admin.py` (callable API: identity / verify / administer /
  recover / evidence_problem; the trainer refuses to continue without verified Sleep exam evidence; rule 39).
- Rules: `RULES.md`. Run file: `z111/engine/r12-run.json` (an unreleased template). Settings: `z111/engine/z111-settings.json`.
- History: zeddy111 seed 28 (S28) lives on in `/var/local/pit/lab/zeddy111-s28` and its run folder, unchanged.

Run tests (they use throwaway sandboxes; none trains or touches a run; the Batch 03 training evidence is a separate
synthetic script in the lab's zb-tools folder, at most 200 lessons per run, run only on Zed's permission):
    cd z111/engine && PYTHONPATH=.:../.. python3 test_*.py
