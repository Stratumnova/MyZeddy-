# Build Android 0.3.1

Use Linux, JDK 21, Gradle 9.9.2, Android SDK 36 with build tools 36.0.0, Python 3.13 and an ARM64 Android target at API 29 or later. Set ANDROID_HOME. Run these from the repository root.

1. Run bash tools/build-public.sh to verify the pinned NumPy 2.2.4 wheel and assemble both unsigned GitHub Edition packages. The script retrieves the dependency from the archived 0.2.6 source bundle if absent and validates both hashes. The Android workflow uses the same command.
2. For the standalone package IDs, use the same wheel and run gradle :pet:assembleRelease :school:assembleRelease without -PpublicPair. Unsigned packages appear under each module in build/outputs/apk/release.
3. For private builds use your own signing key for both matching packages. Self-signed builds cannot update official installs. Keep private keys outside the project. See SIGNING.md for official certificates.
4. For planner checks install NumPy in the host Python environment and run python3 -B tests/check_guided.py. The tests generate plans, reject stale approvals and compare all training and test prompts without starting a trainer.

Gradle runs tools/runtime030.py to patch the pinned 0.2.9 base archive in tools/runtime-base and generate runtime.zip and its digest. Run python3 -B tools/runtime030.py then python3 -B tests/check_030.py for isolated checks. The Android modules and embedded runtime are the release inputs. Historical source mirrors document earlier development. Do not substitute an earlier runtime in a saved learner.

## Shared engine release check

Use GitZeddy as the reference for new engine changes. Keep experimental workspaces and personal training data outside the repository. Stage reviewed source deltas, record supported old and new payload digests and rehearse upgrades on isolated copies. Verify the saved checkpoint hashes, settings and queue state before updating a device. Test the GitHub pair first. Build both editions from the same source and compare the SHA-256 of assets/runtime.zip in both MyZeddy APKs before publication. A matching version label alone does not establish parity.
