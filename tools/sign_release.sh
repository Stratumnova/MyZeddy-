#!/bin/bash
# Run after assembling release and Android test APKs. Never copy secret files into dist.
set -euo pipefail
cd "$(dirname "$0")/.."
S=/var/local/pit/lab/release/zeddybase-private-signing
A=/opt/pit-dev-tools/android-sdk/build-tools/36.0.0/apksigner
D="$1"
mkdir -p "$D"
for app in pet school; do
  case "$app" in pet) name=MyZeddy;; school) name=ZeddyWorkshop;; esac
  for kind in release test; do
    if [ "$kind" = release ]; then
      input="$app/build/outputs/apk/release/$app-release-unsigned.apk"
      output="$D/$name.apk"
    else
      input="$app/build/outputs/apk/androidTest/debug/$app-debug-androidTest.apk"
      output="$D/$name-test.apk"
    fi
    "$A" sign --ks "$S/zeddybase-release.p12" --ks-pass "file:$S/keystore.pass" --ks-key-alias zeddybase-release --out "$output" "$input"
    "$A" verify --print-certs "$output" | tee "$output.cert"
    grep -qi 'c8139a23f7c90f7a2790762ea7d08aab07d6e4b39916acece5c7bd48a9df0175' "$output.cert"
  done
done
sha256sum "$D"/*.apk
