# 🥚 MyZeddy

**An inspectable, sparse byte-level learning system on your phone.**

**Seed 0 edition: 0 learned weights, no pretrained weights, no tokenizer, no preloaded knowledge.** The engine and optional lesson materials are supplied, but nothing is learned until you train it.

**Zeddybase — coming soon.** A future trained foundation for STOP, space and characters; not bundled, not available in this release. Seed 0 does not require STOP or space mastery. MyZeddy is the Android application; Zeddy is the neural model. Zeddy Workshop is its companion curriculum editor. Start at zero learned weights rather than download a pretrained chatbot.

[Website and Observatory](https://myzeddy.neocities.org/) · [Download Seed 0](https://myzeddy.neocities.org/downloads.html) · [Zeddy101 — beginner walkthrough](docs/Zeddy101.md) · [Beginner guide](docs/START-HERE.md) · [Model card](MODEL_CARD.md) · [Architecture](docs/ARCHITECTURE.md) · [Research history](docs/RESEARCH-HISTORY.md) · [AI assistance](docs/CONNECT-AN-AI.md)

**Crawler and AI documentation:** [Project map (`llms.txt`)](llms.txt) · [Website crawler map](https://myzeddy.neocities.org/llms.txt) · [Sitemap](https://myzeddy.neocities.org/sitemap.xml)


## Reproducible zero-weight proof and Zeddybase research journal

- [Zero-weight verification](docs/ZERO-WEIGHT-VERIFICATION.md) · [runnable Python test](docs/verify_zero_weights.py) · [recorded results](data/research/zero-weight-proof.json) · [website proof](https://myzeddy.neocities.org/zero-weight-verification.html).
- [Zeddybase updates through Sleep 900](docs/ZEDDYBASE-UPDATES.md) · [structured journal](data/research/zeddybase-journal.json) · [website journal](https://myzeddy.neocities.org/zeddybase-updates.html).

## Public website and screenshots

- [Interactive Observatory](https://myzeddy.neocities.org/observatory.html) — actual Seed 0 reference at checkpoint 875, 1,527 allocated pathways, 25 committed snapshots (the newer checkpoint 900 aggregate is 1,526 weights); visitors can load their own scan locally.
- [Detailed X-rays](https://myzeddy.neocities.org/observatory-xray.html) · [FAQ](https://myzeddy.neocities.org/faq.html) · [Two-app walkthrough](https://myzeddy.neocities.org/app-walkthrough.html) (18 actual Android screenshots).
- [Website source and assets](website/README.md) · [Screenshot gallery](website/assets/screens) · [Owner analysis scan](website/assets/explorer/owner-reference.zip).

The published snapshot is not a live feed or a pretrained APK; private training state remains on the device.

## Get started
Install both matching ARM64 Android 10+ APKs from the signed release archive. Open MyZeddy, review appearance, seed and settings, prepare lessons with Workshop, then authorize release and start yourself. Install updates over existing apps with the same certificate. Export a private backup before updating; Observatory scans are for analysis, not restoration. No terminal, root, cloud model or PIT account is needed for the standalone apps. Optional device-local hardware guards are off by default; see [Hardware guards](docs/HARDWARE-GUARDS.md).

## Repository map
| Path | Contents |
|---|---|
| pet/ | MyZeddy Android UI, private learning service, Python bridge, X-rays, backup and assistant port |
| school/ | Zeddy Workshop UI, same-signature IPC |
| source-engine/ | Sparse recurrent engine, Adam, growth, reward, consolidation, Sleep, checkpoint, exam and recovery code |
| source-apps/ | Historical companion/bridge source used by the packaged engine |
| vendor/numpy224/ | NumPy 2.2.4 Android ARM64 wheel and arithmetic equivalence fixtures |
| docs/ | Guides, architecture, model and research documentation, dependency notices |
| tests/ | Isolated non-training app fixtures |
| tools/ | Build, runtime verification, release packaging, optional assistant client |

## Zeddybase checkpoint update and optional patch
The latest dated committed owner inventory is checkpoint 900 with 1,526 total weights and 220 hidden channels; the full public Observatory map remains checkpoint 875. See the [checkpoint-only journal](docs/ZEDDYBASE-CHECKPOINTS-2026-12-27.md) and [Seed 1 training materials](Materials/Seed-1/README.md) (six completed sets, 600 lessons). The source-visible 0.2.6 base remains available. [Optional 0.2.7 scoring and shared-pathway patch](releases/0.2.7-optional.md) was applied after checkpoint 600, before Set 7; it preserves existing checkpoints and is not required to start. No trained Zeddybase is distributed.

## Release status
Version 0.2.6 is the Seed 0 edition. The 17 bit-exact arithmetic fixtures establish numeric parity for those operations only, not equivalent learning trajectories. The published Seed 0 template contains zero learned weights; private user runs are never embedded in the APK or source distribution. Historical research seeds are not shipped as pretrained brains. The included exam bank is isolated from training by protocol, not encrypted against a person extracting the APK. Use independently authored unseen tests for external evaluation.

## Build and verify
See [BUILD.md](docs/BUILD.md). Release signing keys and private model backups are never part of the repository. Official release keys are needed to update official installations in place; forks use their own key and application IDs.

## Rights and third-party notices
The original project code and documentation in this release are source-visible and unlicensed. See LICENSE for the rights notice. Third-party components remain under their own licenses. Earlier distributions are not relicensed retroactively.

## Share the project

![MyZeddy hatching chick promotional poster](media/MyZeddy-Artificial-Intelligence-You-Own.png)

**Artificial intelligence you own.** [Download the original shareable PNG](https://raw.githubusercontent.com/Stratumnova/MyZeddy-/main/media/MyZeddy-Artificial-Intelligence-You-Own.png) · [Read the Observatory pathway and weight guide](docs/OBSERVATORY-PATHWAYS.md) · [Open the Observatory](https://myzeddy.neocities.org/observatory.html#pathway-guide).

The chick QR code opens the MyZeddy homepage.


![Guildcraft website QR code](https://myzeddy.neocities.org/assets/guildcraft-qr.png)

Scan to open the Guildcraft website, downloads and documentation.

## Choose the education
Hatch separately from release and training. The starter 100 are optional; create or import any valid set and author a separate sealed exam. See [Zeddy101](docs/Zeddy101.md) and [Sealed exam guide](docs/SEALED-EXAMS.md).

## Contact MyZeddy and contribute

MyZeddy is an email-first project. No Discord, chat room or community account is required. Contact the project directly by email.

- Main project address: [myzeddy.home@gmail.com](mailto:myzeddy.home@gmail.com)
- **Questions:** [myzeddy.home+questions@gmail.com](mailto:myzeddy.home+questions@gmail.com) — Ask about MyZeddy, zero-weight AI, learning, or the project.
- **Help:** [myzeddy.home+help@gmail.com](mailto:myzeddy.home+help@gmail.com) — Get installation, training, checkpoint or app assistance. Bug reports are welcome; include your app version and steps to reproduce.
- **Information:** [myzeddy.home+info@gmail.com](mailto:myzeddy.home+info@gmail.com) — Share observations, research findings, suggestions, useful information or general project inquiries.
- **Development:** [myzeddy.home+dev@gmail.com](mailto:myzeddy.home+dev@gmail.com) — Offer to help with the engine, Android applications, website, documentation or research development.
- **Training:** [myzeddy.home+training@gmail.com](mailto:myzeddy.home+training@gmail.com) — Contribute lesson packs, vocabulary, curriculum ideas, independent exam methodology or training research.

To join the project, use Development or Training. Do not send passwords, API keys, private restore backups, sensitive training information or sealed exam questions and answers. [Contact guide and FAQ](https://myzeddy.neocities.org/faq#contact).

## AI training from zero weights — public source and research index

The [MyZeddy AI-readable research hub](https://myzeddy.neocities.org/ai) links the Android downloads, source code, step-by-step documentation, current public release hashes, development updates and archived pathway data. Start with [project.json](project.json), [llms.txt](llms.txt), [AI question index](ai-index.json), [research index](research-index.json) and [checkpoint history](checkpoints.json).

The website mirror lives under [website/](website/). The [public checkpoint 875 dataset](website/data/seed-0/checkpoint-0875/README.md) includes all 1,527 signed pathways as JSON and CSV, 220 hidden channels, byte coverage, STOP and recurrent structure, and checkpoint differences. It is a dated reference scan, not live data or proof of mastery. The apps are free to download; the project is source-visible, not open-source licensed.

## Training duration and offline website

See [How long does it take to train Zeddy?](https://myzeddy.neocities.org/faq#training-time) for incremental training, selective replay, guarded Sleep and the distinction from conventional epochs. There is no fixed time to fluency. Download the [offline website ZIP](https://myzeddy.neocities.org/offline.zip) or use the [identical GitHub archive](website/offline.zip); it includes the public research guides and maps, not the Android installer or private model state. Latest [checkpoint 900 aggregate](website/data/seed-0/checkpoint-0900/summary.json).
