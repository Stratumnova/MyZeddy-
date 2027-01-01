---
license: other
license_name: unlicensed
license_link: LICENSE
language:
- en
tags:
- byte-level
- sparse-recurrent
- on-device
- research
- android
---
# Zeddy — model card
**Status:** Seed 0 edition, untrained. No pretrained weights or tokenizer. UTF-8 input bytes 0–255, 257 possible output actions including STOP 256. STOP is never an input byte. The committed seed-zero checkpoint starts at width zero, with no learned pathways. Model weights grow under explicit policy; count is a measured result, not a promised capacity.

**Architecture:** sparse direct, input, recurrent and output pathways; tanh hidden state; character credit divided across UTF-8 bytes and separate STOP credit; Adam updates, governed growth, reward and Sleep retention. See architecture and actual source. Output is generated from the model, not a lookup table or external language model. Android 0.3.1 defaults to an adaptive character limit with an action budget of four times the limit plus one for STOP. UTF-8 continuation bytes do not start new characters. A forced cutoff does not count as learned STOP.

**Training:** owner-reviewed 100-row sets, four 25-lesson checkpoint packets; user controls release/start. Training examples contain question and target bytes. Curriculum validation refuses sealed-exam overlap. The bundled references are not automatically training data. Native emoji artwork is cosmetics only.

**Evaluation:** measure autonomous exact answer plus STOP, first-byte correctness, teacher-forced byte matches, STOP margin, exposure, connectivity, per-save weight survival, and independently administered exams. A connected byte is not proof of learned character or word mastery. Synthetic fixtures are not performance results. See research history for preceding experiments and their limitations.

**Zeddybase:** coming soon, no trained foundation is included. STOP and space mastery are goals of the future Zeddybase; neither is a prerequisite for personal Seed 0 learning or Chat.

**Intended use:** educational experimentation and transparent small-model research. Do not assume fluent dialogue, factuality or generalization. Not validated for consequential decisions. No claimed benchmark accuracy for Seed 0.

**Privacy:** brain and checkpoints are app-private; external exports are explicitly saved by the owner. Detailed scans may include lesson text only on explicit selection. Browser Observatory reads local files and does not upload them. Private restore backup is different from the analysis scan.

**Reproducibility:** pinned NumPy 2.2.4, hashes on payload/checkpoints/release, exact arithmetic fixtures. CPU/platform/release differences can affect a learning trajectory. Record seed, settings, curriculum and checkpoint hashes before comparing.
