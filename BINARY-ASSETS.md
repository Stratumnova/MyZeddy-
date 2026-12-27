# Build dependency and complete source archive

The GitHub tree contains the inspectable source, generated reference catalogs, runtime payload, app resources, and dependency notices. The sole large dependency omitted from this tree is the prebuilt Android ARM64 NumPy wheel:

- `vendor/numpy224/numpy-2.2.4-cp313-cp313-android_26_arm64_v8a.whl`
- Size: 9,429,537 bytes
- SHA-256: `1ca73f16e9492f3d928667a5254e1a409022724ad19f3215014fa0ce03162f2a`

It is included in the complete source bundle at [Guildcraft downloads](https://myzeddy.neocities.org/downloads.html). Use that archive to build directly, or restore the wheel to the path above from it. Verify the archive and wheel before use. This is a build dependency, not a pretrained model. No learned weights or tokenizer are bundled.
