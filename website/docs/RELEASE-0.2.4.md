# MyZeddy 0.2.4 release verification
Android 10+ ARM64; Android 14 ARM64 tested. Both APKs use the established release certificate and versionCode 16. Updates install in place; no new learned weights or pretrained model.

Device-local hardware guards: optional thermal severity, battery charge/temperature, available RAM, free private storage, CPU affinity and stable cooldown resume. All custom guards and automatic cooldown resume start disabled. The OS retains its protections. No hardware preferences are transferred in brain backups. See HARDWARE-GUARDS.md.

Verified release build and lint, signed APK alignment and minimum SDK, 17/17 bit-exact numerical fixtures, eleven non-training runtime fixture suites including hardware-limit/cooldown simulation, owner-gated settings, same-signature app IPC, actual Android readings and non-training foreground diagnostic, in-place update preserving queued materials and sealed exam. Website checked at mobile width. No training run or model learning was performed. Different hardware and OS versions still require independent validation.
