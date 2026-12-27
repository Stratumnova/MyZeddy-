# Zeddybase rules (Zed)

Zeddybase is the official clean system from 2026-12-26 on. It started as an unchanged copy of the zeddy111 seed 28 (S28)
source at commit a1259ec (see `ZEDDYBASE-ORIGIN.json`), then got the Batch 01 corrections. S28 itself stays exactly as
it is, in its own repo and run folder, as history. No weights, checkpoints or run state come from S28 or any other run.

Rules marked **PENDING** are known conflicts between the written rule and the code, waiting for Zed's decision in a later
batch. Until then the code's current behaviour stands, unchanged.

## Owner
1. Launch only on Zed's word. Settings, growth and pruning change only by Zed, at a pause, and every change is logged.
2. Engine changes only by Zed's order, read back to him first.
3. No surgery. A single weight may be set by hand only on Zed's explicit order, at a save boundary, with the original save
   kept (`owner-boundary-surgery.json`, the Surgery 1 tool). The 33% special reward cap exists so this is needed less.
4. Zed decides growth (`grow 50 / 200 / 500`) and owner-ordered prunes (ordinary or use-rule) at a growth pause.
   Standing permission (Zed, Batch 02, C01): every 25 lessons the trainer's automatic maintenance may (a) merge units whose
   outputs stay exactly the same and (b) remove at most 2 weights with |w| < 0.01 that are not frozen, not newborn and
   unchanged for 50 lessons, each only if loss, right answers and context do not get worse. Thresholds, cadence and the cap
   of 2 are unchanged. Every committed merge and removal is recorded with its reason in the save (`last_maintenance`).

## Birth
5. One zero: a Zeddybase model is born from 0 weights with its own birth certificate. No weights, optimizer state,
   reward state, Sleeps, approvals, tags or lineage come from any earlier run. S28 and every earlier line are reference only.
   Zeddybase is not born yet: its settings and birth certificate are applied at the approved birth.
5a. Seed (Zed 2026-12-26): Zeddybase is born with seed 0. The seed names the training-materials line: the same seed when
   new lessons are added after the existing lineage, or for an identical restart; the next seed for a restart from zero with
   any change to the questions, answers or order already established. A save resumes only with the same seed and the same
   share mode as its birth. Any whole number 0 or more is valid. The engine is deterministic: the random generator is saved
   with every checkpoint but no current learning code draws from it.
6. The engine can start a run from another run's save (`birth_from` in the run file). That is used only on Zed's explicit
   order and never for a run described as a zero birth (F08).

## Lessons
7. A **set** is 100 lessons, named set1, set2, … Each set ends with one Sleep (at every 100th lesson) and is examined by
   its own sealed exam. The 100 is fixed: the trainer refuses any `set_length` other than 100 (F06).
8. A **pack** is what one release adds: a whole number of 25-lesson blocks (saves come every 25 lessons). A pack is usually
   one set; a shorter pack is allowed and ends between Sleeps (E04). The Sleep schedule never moves.
9. One set at a time, reviewed before the next is written. Sets may be queued back to back (still one Sleep and one
   checkpoint each) only when Zed says so.
10. Lessons come from Zed's training materials, one released pack at a time.
11. Vocabulary is any and all: no word or content rules on what this model may learn.
12. Every lesson is `[skill, question, answer]`: three non-empty strings (E08). An empty answer (a stop-only lesson) is
    not supported yet (research). An answer made only of spaces is allowed when the lesson is written that way (E02,
    Zed 2026-12-26); a *generated* answer that is only spaces, when the lesson asks for something else, still gets the
    steep hit (rule 19).
13. Repeats are allowed: the same question with the same answer as often as the plan needs (E01, Zed 2026-12-26).
14. Right answers only. Lesson kinds with an exact rule are checked at release (by exact kind name):
    copy kinds (the answer is the question's exact bytes) and counting kinds ("Name, 45" -> "6.": the last digit plus
    one, then a full stop). A question may have more than one answer in a plan only if each answer is correct and Zed has
    listed every one of them in `z111/curriculum/accepted-answers.json` (manual kinds only). Copy and counting kinds have
    one right answer. Note: reward and exams still score a free answer by exact match to its own lesson's answer, so a
    second correct answer can be scored as wrong until that is designed (research).
15. Common bytes (space, e, a, …) may appear as often as real text needs. They rotate position (front, middle, end) and
    neighbours, and every byte gets rest lessons between runs of appearances. No byte may be fed to one hidden unit in
    the same place lesson after lesson (the s->H13 lesson). The latch alarm watches the brain, not only the counts.
16. Sealed exams contain only forms never taught. `z111/exam/sealed-catalog.json` lists every sealed exam file in the repo
    with its sha256 (17 at Batch 01: the 13 set exams and the 4 old S26 exams). No lesson question and no accepted answer
    may be the question of ANY catalogued exam, scheduled or not; answers may be the same. A changed, missing or
    uncatalogued exam file refuses releases, the trainer and exams. New exams join only on Zed's order
    (`exam_catalog.py add STAGED --as NAME-exam.json`: the staged file lies outside `z111/exam` and `z111/curriculum`, and the
    exam and the catalog are published together as one release; refused while a pre-Sleep snapshot waits), and the next
    release locks the new catalog. Every 100-lesson set a plan completes names its
    exam (`--exam`), kept in the run file's sets. Exams are read-only and never train. Release reports give counts and
    file names only, never exam text. Re-giving an exam at another save is allowed.

## Training settings (`z111-settings.json`)
16a. Every setting has one role in `settings-policy.json` (Batch 02, F07): runtime-settable (shares, reward step, steep hit
    points and cap, watch list; through `owner.py` only), birth-locked (seed, share mode), policy-fixed (changed only by Zed's
    order through a new release), reserved, or metadata. Release, `owner.py` and the trainer refuse unknown keys, wrong types
    (true/false is never a number; 2.0 is not 2), out-of-range values and any change to a fixed value.
17. EOS gate off: the stop (EOS, output action 256) trains on every lesson, after the answer's bytes.
18. Stop and space share (`share_mode`, checked the same way by release, `owner.py` and the trainer: `share_policy.py`):
    - `owner`: Zed's own shares, each above 0 and at most 1.0.
    - `auto_balanced`: set at each release to a quarter of the plan's fair share (rounded down to 0.001), never below
      0.005 and never above half the fair share, logged. If 0.005 is above that ceiling the release is refused (E05).
    Any other mode, any value that is not a real finite number, zero, negatives and values over the cap are refused.
    Stop-only lessons would cancel the share (the loss is averaged per lesson): another reason they wait (research).
19. Reward: per skill, 1% per answer (setting 1–5%), up after a wrong answer, down after a right one, capped at ±25%.
    Weights on the watch list get the 33% special case. No streak escalation.
    Steep hit: an empty or space-only generated answer adds 1 point (setting 1–5) on top of the wrong-answer step, at
    most 5 times per set. The next one raises an **intervene** flag for Zed instead.
20. Birth cap: a weight born awake starts at 33% (`birth_fraction`) of a learning step whose gradient is clipped at 1
    (`birth_gradient_clip`). Sleep is unchanged. Both are policy-fixed (Batch 02, F03): not owner-settable at run time.
21. New weights are protected from removal and rewiring until two accepted Sleeps after their birth (`birth_protection_sleeps`
    = 2, read from the settings; a Sleep a weight is born in and rolled-back Sleeps do not count). This holds everywhere
    weights are removed or merged (Batch 02, C02/C03): automatic and owner pruning, use-rule pruning, and consolidation, where a
    merge group is skipped whole if any of its units is frozen or newborn. It protects from removal; it does not freeze training.
21a. Use-rule pruning (Batch 02, C04) removes a weight only if every answer position that was right (EOS counted as its own
    position) stays right in every affected lesson, and the total loss rises at most 0.5%. Gained positions are then kept too.
22. Memory at Sleep: the relaxed memory test (level 2+ kept when loss, retention and margin do not get worse); new memory
    self-loops start at 0.3. Watch the loops: they climbed slowly in Test C.
    Sleep keep rule (seed 27 settings): context drop at most 13%, loss rise at most 0.1%, margin drop at most 1%, loss or
    margin improves, up to 10 right answers lost if at least 3 are gained.
    Decided (Zed, Batch 02, B01 option A): both checks stay as they are. The structural step's own guard and its trade rule
    decide which trial is tried; the final combined check then refuses any lost right answer or loss rise for the whole Sleep,
    so the final check governs. Every Sleep records each stage's decision, the trade checks of each structural trial, the
    inner-guard counts, the lessons lost and gained and their byte positions (diagnostic only), and what refused it.
23. Runaway cap: its own (free-running) answers stop after 8 characters. Teaching is not affected.
    **PENDING (research, F05):** the `runaway_cap_chars` setting is not read; the code fixes 8, and reward, Sleep, growth
    and exams each look a different distance ahead.

## Releases
24. A release is validated completely first (plan size a multiple of 25, set_length 100, lessons, answer checks,
    accepted answers, every catalogued sealed exam, each completed set's exam, shares), then the plan, the run file, the
    settings and the integrity manifest are published together as one recoverable release (`release_journal.py`). A new
    plan is always a NEW file in `z111/curriculum/plans/`; a release can write nothing else but the run file, settings and
    manifest, so it never overwrites a plan, a lesson set, a sealed exam or the accepted-answers list. A refusal or a crash
    leaves the previous release exactly as it was; a crash is finished or undone by the next release or by
    `release_curriculum.py --recover` (the whole journal is checked before any file is touched).
24a. Owner settings (`owner.py set`, `owner.py watch`) take the same release lock and publish the settings and the manifest
    as one journal entry; refused while a trainer runs. In Zeddybase the Myzeddy app and the Workshop change nothing
    themselves (Batch 04): the app's Run and Stop call `owner.py start` / `owner.py stop` and show what it answers, Pause is
    off, and every Workshop write (release, settings, switches, growth, prune, tags, queue, uploads, side runs) is refused.
    Only reading, and lesson drafts in the Workshop's own folder, remain.
25. The launcher takes the release lock BEFORE loading any engine code and the trainer holds it for the whole run: no
    release or setting can change files under it. It refuses to start if the settings it loaded differ from the files on
    disk, while a release journal is pending, if any engine file is missing from or different to the manifest, if the
    manifest is for another run, or if `accepted-answers.json` or the sealed catalog changed since the release.
25a. Owner tools only ever signal a process they have CONFIRMED is this repo's trainer (same script, same folder, same start
    time checked again just before the signal); a process they cannot confirm blocks start and settings but is never signalled.

## Records
26. Saves every 25 lessons, hash-chained; each pins its neural and governance files.
27. Tracker every 25 lessons: births with birth values, biggest weights, latch alarm, reward levels at cap, steep hits,
    stop learning. Set exam at every Sleep. Each exam file named for a set is its own administration in the report,
    even when two sets use the same exam content (F01). An exam that will be given needs a non-empty prompt, answer and
    subject on every item (Batch 02); reserve-only exams need only their questions.
28. No secrets on the SD card. Never print signing passwords or the control token.
29. Each run has its own mailbox beside its run and exam folders (`/var/local/pit/live-runs/<run>-mailbox`), made at launch.
    No run writes to a shared /storage or /mnt Zeddy folder. The mailbox and the run folder are made only after the plan,
    the settings, stop_at and any saved state have been checked: a refused start makes neither (Batch 03).

## Run control (Batch 03, `run_control.py`)
30. `stop_at` in `r12-run.json` is enforced: the run stops after committing that save. A whole number, a multiple of 25,
    0 < stop_at <= lessons; the template (0) cannot start; release and continue set it to the plan's length; `owner.py
    stop-at N` changes it while stopped (same lock and journal as settings). Equal to the last save: nothing trains.
    Below it: refused (a run is never rolled back implicitly).
31. `owner.py stop` writes a stop request naming the run and the trainer process; the trainer reads it only at committed
    saves (before the first lesson of a start and right after each save, so after a Sleep's save) and stops there: nothing
    is lost. Consumed once (archived). A request for another run or process stops the run and refuses the next start until
    `owner.py stop --clear`. `owner.py stop --now` stops before the next lesson; the lessons since the last save run again.
32. Pre-Sleep pause, off unless `owner.py presleep on`: at each 100th lesson the trainer saves the state after that lesson's
    awake part (a pre-Sleep snapshot and its marker, never a joint) and stops. The Sleep runs only after `owner.py sleep`
    approves exactly that marker; the next start runs the Sleep, maintenance and save of that lesson once and goes on. The
    marker must match its snapshot, the last save, the run, the plan, the settings, the seed and the share mode, or the
    start is refused and nothing is touched. Settings, prune and surgery orders wait until the Sleep is done. Exams only
    ever follow a committed (after-Sleep) save.
32a. While a pre-Sleep snapshot waits (Batch 04): `stop_at` may not be set below its lesson (it commits that save), and
    no release, continuation or setting change is allowed, because the snapshot is bound to the plan and settings it was
    saved with. Only `owner.py sleep`, the stop controls and the resume remain.
33. Crashes: before a pre-Sleep marker exists the run resumes from its last save (lessons replay exactly); after it, from
    the snapshot (the awake lesson is never trained twice; only one Sleep is ever committed; the Sleep telemetry log may
    show an interrupted attempt). A snapshot whose lesson is already saved is archived, never run.

38. Rollback (`rollback.py`, owner request 2026-12-26): explicit only, never part of training. `plan STEP` shows exactly what
    would move; `apply STEP --approval DIGEST` needs that digest, a stopped run and an unchanged state. Everything after save
    STEP (later saves, their exam results and records, the later branch's growth approvals and orders) is moved, never
    deleted, into `<run>-rollbacks/<id>/` as one recoverable transaction; saves 0..STEP stay untouched. Nothing is launched.
    While a rollback is unfinished the trainer and releases refuse (`rollback.py recover`). A rollback is not a new seed.
    2026-12-27 (GPT audit of 025858c): the journal holds only archive-relative paths and is durable before the first move;
    `recover` validates the whole journal and every file (exactly one side present, digest equal) before restoring anything,
    restores the history byte for byte and checks the restored chain before marking it undone. A crash while preparing
    (archive folder, no journal) is marked abandoned, never deleted. Archive ids are numbered (`-01`, `-02`, ...) and part of
    the approved plan, so an identical later rollback never needs a manual archive edit. Links are never followed. While a
    rollback is unfinished every owner change (start, stop-at, presleep, sleep, grow, prune, set, watch), release, continue
    and exam catalog addition refuses. After a rollback to save 0, changing the established lessons is refused on the same
    seed (rule 5a: the next seed is Zed's decision).
39. Sealed set exam evidence (`z111/exam/exam_admin.py`, 2026-12-27): at each Sleep save the exam of every set ending at or
    before it is administered, only after the save, its digests, seed, plan binding and the sealed catalog are verified. It
    is published through a durable marker (`admin-NNNNN.json`, prepared -> committed) with the public report
    (`exam-g1-NNNNN.json/.md`: counts only, never a question, answer or model output) and the private diagnostics
    (`private/`). A result counts only when committed, unchanged and current. Interrupted, damaged or missing results are
    moved to `broken/` (never deleted) and computed again with the same metrics; a committed result for another identity is
    refused and kept. The trainer refuses to continue while any Sleep save up to the latest save lacks verified evidence
    (`exam_admin.py recover`). Exam questions, metrics and the 65% pass line are unchanged.

## Separation (Batch 04)
34. Zeddybase runs apart from every earlier line. No file in the repo names another line's folder, not even to read it. Its
    lesson material in the release path is Set 1 only; the seed 26-28 sets, their generators and ledger are archived in
    `archive/s26-s28-materials/` with their hashes (never released); the 17 sealed exams stay catalogued as exclusion guards.
35. One trainer on the phone at a time. Zeddybase holds its own wake lock (`pit-zeddybase-ab`) and refuses to start while
    another line's trainer runs or holds the earlier lines' wake lock; it never signals or changes another line, and never
    restores the phone-wide core control while another line is running. This is cooperative: it cannot stop an earlier line
    from being started by hand later, so Zed does not start one while Zeddybase trains.
36. `owner.py start` reports "running" only once the trainer has passed its start checks (`trainer-started.json` names that
    process); a refused start shows the reason and starts nothing else (no exam watcher).
37. Records, handoffs and research notes live in `records/` (not in git, never read by the engine): the audit exchange is
    `records/audit/exchange/`. The Batch 01-03 exchange stays where it was written, unchanged, and is indexed there.
