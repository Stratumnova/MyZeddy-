# Release identity and update policy
Application IDs:
- com.thepit.zeddybase.standalone.pet
- com.thepit.zeddybase.standalone.school

Both APKs use the dedicated Zeddybase release certificate, SHA-256:
c8139a23f7c90f7a2790762ea7d08aab07d6e4b39916acece5c7bd48a9df0175

For each upgrade, use the identical signing key and package IDs and increase versionCode. Sign both packages with the same key. Keep the private key and password offline or in an owner-controlled encrypted backup outside source and distribution archives. Loss of the key can prevent future updates. The public certificate is safe to distribute. Never publish the private key.

Build commands: Gradle :pet:assembleRelease :school:assembleRelease with -PzeddyVersionCode=N and -PzeddyVersionName=X.Y.Z. On PIT use tools/sign_release.sh with a private output directory. Test each exact signed APK and verify fingerprints before distributing. The local device instrumentation builds are not distribution artifacts.
