# MyZeddy · Android AI training from zero learned weights

A sparse recurrent byte-level engine starts with an empty learned parameter dictionary. Direct, input, recurrent and output edges appear during learning. Inspect the [engine](https://github.com/Stratumnova/MyZeddy-/blob/main/source-engine/src/core/raw_sparse_engine.py), [zero-weight verification](https://github.com/Stratumnova/MyZeddy-/blob/main/docs/ZERO-WEIGHT-VERIFICATION.md), [architecture](https://github.com/Stratumnova/MyZeddy-/blob/main/docs/ARCHITECTURE.md) and [model card](https://github.com/Stratumnova/MyZeddy-/blob/main/MODEL_CARD.md).

## Android 0.3.0 · ARM64 · Android 10+

[First run](https://myzeddy.neocities.org/guide.html) · [Every button](https://github.com/Stratumnova/MyZeddy-/blob/main/docs/BUTTONS.md) · [Signed release](https://github.com/Stratumnova/MyZeddy-/releases/tag/v0.3.0) · [Checksums](https://github.com/Stratumnova/MyZeddy-/blob/main/releases/SHA256SUMS.txt)

**GitHub Edition** · New installation · [MyZeddy APK](https://github.com/Stratumnova/MyZeddy-/releases/download/v0.3.0/MyZeddy-GitHub.apk) · [Workshop APK](https://github.com/Stratumnova/MyZeddy-/releases/download/v0.3.0/ZeddyWorkshop-GitHub.apk)

**Owner Edition** · Update original standalone apps in place · [MyZeddy APK](https://github.com/Stratumnova/MyZeddy-/releases/download/v0.3.0/MyZeddy-Owner.apk) · [Workshop APK](https://github.com/Stratumnova/MyZeddy-/releases/download/v0.3.0/ZeddyWorkshop-Owner.apk)

Keep each pair together. Each edition has its own package IDs, certificate and private learner. [Installation details](https://github.com/Stratumnova/MyZeddy-/blob/main/docs/DOWNLOADS.md).

## Public scans and practice

[Research and release notes](https://github.com/Stratumnova/MyZeddy-/blob/main/releases/0.3.0.md) · [Seed 0 — mixed bytes, closed](https://github.com/Stratumnova/MyZeddy-/blob/main/Materials/Seed-0/) · [Seed 1 — controlled, ongoing](https://github.com/Stratumnova/MyZeddy-/blob/main/Materials/Seed-1/). Both use model initialization seed 0. Training.zip is the historical Seed 0 archive.

### Historical Seed 0

The first 1,000 lessons grew the model from 0 to 1,617 weights across 220 hidden channels. The separate scan timeline continues through save 1,075 with 1,649 weights. Set 11 is incomplete in this snapshot.

[Research report](https://myzeddy.neocities.org/zeddybase-updates.html) · [44 scans](https://myzeddy.neocities.org/assets/explorer/owner-reference.zip) · [Training.zip](https://myzeddy.neocities.org/Training.zip) · [Build and data provenance](https://myzeddy.neocities.org/docs/PROVENANCE.md)

## Source and tests

- [MyZeddy](https://github.com/Stratumnova/MyZeddy-/blob/main/pet) runs the learner. [Workshop](https://github.com/Stratumnova/MyZeddy-/blob/main/school) edits lessons and exams. [Guided planner](https://github.com/Stratumnova/MyZeddy-/blob/main/pet/src/main/python/guided.py) generates subject-specific sets, checks held-out prompts and estimates time from saves.
- [Build instructions](https://github.com/Stratumnova/MyZeddy-/blob/main/docs/BUILD.md) · [Android workflow](https://github.com/Stratumnova/MyZeddy-/blob/main/.github/workflows/android.yml) · [Signing identities](https://github.com/Stratumnova/MyZeddy-/blob/main/docs/SIGNING.md) · [Dependency provenance](https://github.com/Stratumnova/MyZeddy-/blob/main/BINARY-ASSETS.md).
- Run python3 -B tests/check_guided.py from the project root with Python 3.13 and NumPy. Each subject uses a disposable workspace. Release preview stops before training.
- [Zeddybase journal](https://github.com/Stratumnova/MyZeddy-/blob/main/docs/ZEDDYBASE-UPDATES.md) · [Pathway maps](https://myzeddy.neocities.org/observatory.html) · [How to read a scan](https://github.com/Stratumnova/MyZeddy-/blob/main/docs/OBSERVATORY-PATHWAYS.md) · [Independent exams](https://github.com/Stratumnova/MyZeddy-/blob/main/docs/SEALED-EXAMS.md) · [Research history](https://github.com/Stratumnova/MyZeddy-/blob/main/docs/RESEARCH-HISTORY.md).
- [Website source](https://github.com/Stratumnova/MyZeddy-/blob/main/website) · [AI reading guide](https://github.com/Stratumnova/MyZeddy-/blob/main/llms.txt) · [Lesson materials](https://github.com/Stratumnova/MyZeddy-/blob/main/Materials) · [Optional assistant setup](https://github.com/Stratumnova/MyZeddy-/blob/main/docs/CONNECT-AN-AI.md).

## Rights and third-party notices
The original project code and documentation in this release are source-visible and unlicensed. See LICENSE for the rights notice. Third-party components remain under their own licenses. Earlier distributions are not relicensed retroactively.

## Contact MyZeddy and contribute

MyZeddy is an email-first project. No Discord, chat room or community account is required. Contact the project directly by email.

- Main project address: [myzeddy.home@gmail.com](mailto:myzeddy.home@gmail.com)
- **Questions:** [myzeddy.home+questions@gmail.com](mailto:myzeddy.home+questions@gmail.com) — Ask about MyZeddy, zero-weight AI, learning, or the project.
- **Help:** [myzeddy.home+help@gmail.com](mailto:myzeddy.home+help@gmail.com) — Get installation, training, checkpoint or app assistance. Bug reports are welcome; include your app version and steps to reproduce.
- **Information:** [myzeddy.home+info@gmail.com](mailto:myzeddy.home+info@gmail.com) — Share observations, research findings, suggestions, useful information or general project inquiries.
- **Development:** [myzeddy.home+dev@gmail.com](mailto:myzeddy.home+dev@gmail.com) — Offer to help with the engine, Android applications, website, documentation or research development.
- **Training:** [myzeddy.home+training@gmail.com](mailto:myzeddy.home+training@gmail.com) — Contribute lesson packs, vocabulary, curriculum ideas, independent exam methodology or training research.

To join the project, use Development or Training. Do not send passwords, API keys, private restore backups, sensitive training information or sealed exam questions and answers. [Contact guide and FAQ](https://myzeddy.neocities.org/faq#contact).
