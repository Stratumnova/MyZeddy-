# MyZeddy · Android AI training from zero learned weights

Both editions share the same character credit, Sleep policy and controls. GitHub uses amber and Owner uses teal. Each has an independent learner. [Upgrade notes and research](https://github.com/Stratumnova/MyZeddy-/releases/tag/v0.3.1). Back up while idle and update the matching pair in place. Review settings and queued lessons before resuming.

A sparse recurrent byte-level engine starts with an empty learned parameter dictionary. Direct, input, recurrent and output edges appear during learning. Inspect the [engine](source-engine/src/core/raw_sparse_engine.py), [zero-weight verification](docs/ZERO-WEIGHT-VERIFICATION.md), [architecture](docs/ARCHITECTURE.md) and [model card](MODEL_CARD.md).

## Android 0.3.1 · ARM64 · Android 10+

[First run](https://myzeddy.neocities.org/guide.html) · [Every button](docs/BUTTONS.md) · [Signed release](https://github.com/Stratumnova/MyZeddy-/releases/tag/v0.3.1) · [Checksums](releases/SHA256SUMS.txt)

**GitHub Edition** · Install or update GitHub · [MyZeddy APK](https://github.com/Stratumnova/MyZeddy-/releases/download/v0.3.1/MyZeddy-GitHub.apk) · [Workshop APK](https://github.com/Stratumnova/MyZeddy-/releases/download/v0.3.1/ZeddyWorkshop-GitHub.apk)

**Owner Edition** · Update original standalone apps in place · [MyZeddy APK](https://github.com/Stratumnova/MyZeddy-/releases/download/v0.3.1/MyZeddy-Owner.apk) · [Workshop APK](https://github.com/Stratumnova/MyZeddy-/releases/download/v0.3.1/ZeddyWorkshop-Owner.apk)

Keep each pair together. Each edition has its own package IDs, certificate and private learner. [Installation details](docs/DOWNLOADS.md).

## Public scans and practice

[Research and release notes](releases/0.3.1.md) · [Seed 0 — mixed bytes, closed](Materials/Seed-0/) · [Seed 1 — controlled, ongoing](Materials/Seed-1/). Both use model initialization seed 0. Training.zip is the historical Seed 0 archive.

### Historical Seed 0

The first 1,000 lessons grew the model from 0 to 1,617 weights across 220 hidden channels. The separate scan timeline continues through save 1,075 with 1,649 weights. Set 11 is incomplete in this snapshot.

[Research report](https://myzeddy.neocities.org/zeddybase-updates.html) · [44 scans](https://myzeddy.neocities.org/assets/explorer/owner-reference.zip) · [Training.zip](https://myzeddy.neocities.org/Training.zip) · [Build and data provenance](https://myzeddy.neocities.org/docs/PROVENANCE.md)

## Source and tests

- [MyZeddy](pet) runs the learner. [Workshop](school) edits lessons and exams. [Guided planner](pet/src/main/python/guided.py) generates subject-specific sets, checks held-out prompts and estimates time from saves.
- [Build instructions](docs/BUILD.md) · [Android workflow](.github/workflows/android.yml) · [Signing identities](docs/SIGNING.md) · [Dependency provenance](BINARY-ASSETS.md).
- Run python3 -B tests/check_guided.py from the project root with Python 3.13 and NumPy. Each subject uses a disposable workspace. Release preview stops before training.
- [Zeddybase journal](docs/ZEDDYBASE-UPDATES.md) · [Pathway maps](https://myzeddy.neocities.org/observatory.html) · [How to read a scan](docs/OBSERVATORY-PATHWAYS.md) · [Independent exams](docs/SEALED-EXAMS.md) · [Research history](docs/RESEARCH-HISTORY.md).
- [Website source](website) · [AI reading guide](llms.txt) · [Lesson materials](Materials) · [Optional assistant setup](docs/CONNECT-AN-AI.md).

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
