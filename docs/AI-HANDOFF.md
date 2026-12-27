# MyZeddy — Seed 0 edition
Status: NOT A PUBLIC RELEASE. Manual Seed 0 controls are enabled in 0.1.8 and 0.1.9, but authorization, hatch preparation, and Start require separate local owner confirmations. Public release remains unauthorized. Owner-only rollback/recovery uses explicit previews and approvals; assistants can suggest but not execute commands. Do not invent checkpoint numbers, model answers, scores or readiness. Ask for the newest pre/during/post report before analysis.

## Engine identity
See ENGINE-ORIGIN and APPS-ORIGIN. The exact research engine source is in source-engine; app precursor in source-apps; portable code is separate. Python 3.13 + custom Android NumPy 2.2.4, matching PIT NumPy. 17 arithmetic fixtures matched bit-for-bit; full learning equivalence is not established. Do not change learning math or safety caps to make a platform port work. No runtime repetition penalties or forced EOS; observation truncation is not EOS.

## Pedagogy and controls
- Start from zero learned weights; UTF-8 byte-level training, learned EOS action 256. Four 25-question packets per 100-lesson set, every 25 a committed save, every 100 a Sleep and sealed exam. User chooses the next set after review with a reviewed queue of up to four sets; automatic progression remains held in 0.1.8.
- The optional suggested starter set uses identical question/answer character copies, original 100-character order: first 50 unchanged, next 40 add period, last 10 add space then period. STOP .500, space .055, owner mode. No literal stop emoji in answer.
- Repeated identical Q/A allowed. Different valid answers may require accepted-answer policy; no wrong-answer substitution. No sealed exam prompt in any training or assisted generation. Do not reveal sealed exam items in reports.
- Source rules and exact settings: source-engine/RULES.md, z111/engine/settings-policy.json, z111-settings.json. Preserve all fixed caps, policy-fixed values, newborn protection and growth/Sleep acceptance.
- Seed follows material lineage: append new lessons or exact replay keeps seed; changed established material when restarting from zero requires next seed.
- Backup before rollback; later progress is archived, never silently deleted. Rollback journal must be fully recovered before changes. Stop and pre-Sleep are distinct; only exact approved snapshot can resume. No automatic release or launch from a chat or imported file.

## Assistant workflow
1. Read owner's current report and this file (the application handoff in the current report is sufficient for initial setup). Identify current model, checkpoint, plan digest, pause and authorization; do not infer from older chat.
2. Propose material no more than one set ahead unless the owner requests a longer approved queue.
3. Use Workshop's Markdown export as the exact schema sample. Preserve literal UTF-8, whitespace, question, answer and kind. Import is draft only; validation against all saved plans, queues and sealed catalog happens inside Workshop. Never execute imported files.
4. Owner explicitly validates, releases and starts when authorized. On report analyze committed metrics and raw answers, distinguish teacher forcing from autonomous output, EOS vs observation cutoff.
5. No credential, sealed exam text, arbitrary shell or raw checkpoint is required by a chat assistant.

## Storage and source
MyZeddy owns private engine state; Workshop uses a same-signature Android IPC provider. User-selected Documents/MyZeddy is for imports/exports/reports/backups, not live mutable weights. Internal source mirror and signed payload should remain auditable. Reference model must be verified and separately read-only. The v3 exam and rollback transactions are connected and fixture-tested; owner launch requires explicit local authorization; automatic sequence stays held. No fixture should be mistaken for a trained model. Workspace backup/restore and byte-compatible payload migration are implemented; incompatible payloads fail closed.

## Optional assistant interface
See CONNECT-AN-AI.md and the matching PDF. Local MCP at 127.0.0.1:18765, token-protected, off by default, 15-minute session. It provides bounded read-only X-rays and suggestions, never engine mutations. Cloud assistants need a separate trusted relay; manual Markdown exchange needs no relay. The Android foreground service has a diagnostic-only mode; the diagnostic never executes training. Manual release and Start are available after local owner authorization, and are distinct actions.

## Application identity and owner-only settings
MyZeddy is the app; Zeddy is the model/brain. Before Zeddy's first committed save, both apps share cosmetic appearance settings. These are never model input or engine parameters and are backed up with the draft.
Wipe MyZeddy is a local owner-only Android private-data reset. It requires Developer Options, an idle engine, a fresh review and the exact typed phrase WIPE MYZEDDY. It resets the brain and its private archives; user-exported documents remain untouched. Never propose, trigger, or automate a wipe via a remote assistant. Verify an external backup first if the owner wants to retain state.
PIT or another local client may inspect release, queue, sequence, rollback and exam recovery previews and submit proposals. All actual state-changing engine actions remain owner-confirmed via the app; automatic sequence execution is held.

Version 0.1.9 adds local analysis-only Observatory ZIP export and cosmetic emoji pair art. See WEB-TOOLS.md. Neither action trains or modifies the brain.
