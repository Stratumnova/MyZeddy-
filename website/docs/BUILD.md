# Build from source
Android ARM64 (min API 29, compile SDK 36), JDK compatible with AGP, Gradle 9.9.2, Chaquopy 17.2 and Python 3.13. Install SDK/platform and build tools 36.0.0. Set sdk.dir in local.properties or ANDROID_HOME. The native wheel included under vendor/numpy224 was built for Python 3.13 Android API 29 ARM64, not desktop Python. Configure Python executable in pet/build.gradle if different.

The repository includes the exact runtime.zip verified in the APK. To regenerate it from its two source mirrors, run python3 tools/build_payload.py, which applies documented portable bridge adaptations and writes a digest. Do not replace the engine payload into an existing private brain without a verified migration. Verify source and wheel checksums before building.

Run gradle :pet:assembleRelease :school:assembleRelease :pet:lintRelease :school:lintRelease. Supply your own signing configuration using Android apksigner and zipalign; official release cert is public but its private key is not included. For local verification, test Python bridge with NumPy 2.2.4 on a disposable workspace and use the supplied test scripts. tools/verify_apk_runtime.sh and tools/device_smoke.py are PIT-specific release evidence helpers, not prerequisites for using the Android apps. Their paths must be adapted for another development host. Android Instrumentation tests are never bundled in end-user releases.

No training is part of packaging or fixture verification. Do not claim a learning benchmark from the arithmetic tests.

Version 0.2.5 uses atomic non-replacing rename for governance, joint checkpoint, pre-Sleep and approval publication. Android ARM64 uses the Linux renameat2 operation without hard links. Failure refuses publication; the commit marker remains the only resume authority. The exact four-file migration is hash-bound and archives the previous workspace.

Version 0.2.6 changes presentation and Android worker status only. The runtime payload and research engine remain unchanged.
