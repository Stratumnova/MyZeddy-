# System architecture
## Components and data flow
Workshop prepares raw question/answer rows → curriculum policy and owner's release review → MyZeddy foreground service → sparse model ticks, loss, Adam and growth → immutable joint checkpoint → Sleep/retention and exam boundary → report/next owner decision. No automatic progression is required. The optional assistant port makes proposals; authorized owner controls remain explicit.

## Neural representation
For each input byte b, direct edges d:b:y contribute to output y; input edges i:b:j contribute to hidden unit j; recurrent edges r:k:j combine previous hidden activations; output edges o:j:y contribute to output logits. Hidden activation is tanh. Absent edges contribute zero. Softmax includes all 257 outputs, even those having no edge. The answer targets plus STOP receive weighted loss; the prompt supplies context. See source-engine/src/core/raw_sparse_engine.py and z111/engine/engine_candidate.py for exact math. Sparse parameters and optimizer state are stored alongside metadata in checkpoint archives.

## Learning and governance
The engine computes weighted cross-entropy and sparse gradients using the above topology. Adam policy, reward tags, birth clipping, newborn protection, scheduled growth and retention are implemented in the engine source, not the UI. Inspect reward_adam.py, reward_v2.py, regulated_growth_candidate.py, structural_candidate.py, sleep_transaction.py, sleep_connected.py and trainer_candidate.py. Sleep tries changes under retention rules, logs trial evidence, and retains only accepted committed state; a trial is not a committed weight.
Curriculum policy, share policy, settings policy, run_control, release_journal, joint_commit and rollback enforce approval and recoverability. Exam admin validates identity, schedule and durable results; the app reports only aggregate evidence. The engine snapshot originates from ENGINE-ORIGIN; the mobile bridge prepares a Seed 0 template rather than copying historical learned state.

## App boundaries
MyZeddy owns the private workspace, foreground worker, settings, checkpoint, backup, and ContentProvider. Workshop uses a signature-restricted provider; it does not maintain a second brain. The UI can export files through Android's Storage Access Framework. Optional loopback assistant protocol is distinct from PIT and does not expose an unrestricted shell. Wipe resets app-private state after local typed confirmation, not external archives.

## Observatory schema
myzeddy-observatory-v1, details_version 2: scan.json in a bounded ZIP. Committed steps, widths, sparse pathway keys/weights, checkpoint hashes, available numeric metrics, byte and codepoint exposure, connectivity, signed-weight census, aggregate verified exam records, latest 100 forward-only lesson observations (with text optional), first 500 sanitized Sleep events. Older answer observations are not included in the current export. Full graph is bounded to 25 recent saves and 120,000 total pathways; insufficient data is explicitly absent, not simulated. STOP 256 is a model action. Scan is read-only and not a checkpoint or backup. Browser practice scans use a separate capped educational model.

## Emoji data
Catalog contains fully qualified Unicode emoji sequences. A pair such as 🚀🍕 is two sequences of UTF-8 bytes, not a new encoded character. The optional local artwork is drawn by the device font and does not alter bytes or train the model. Android font support depends on OS. Reference catalogs are for manual selection and lesson creation. No proprietary Google Emoji Kitchen stickers are redistributed.
