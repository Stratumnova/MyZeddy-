#!/bin/bash
set -euo pipefail
wheel=vendor/numpy224/numpy-2.2.4-cp313-cp313-android_26_arm64_v8a.whl
if [ ! -f "$wheel" ]; then
  src=$(mktemp)
  trap 'rm -f "$src"' EXIT
  curl -fsSL --retry 3 https://myzeddy.neocities.org/releases/MyZeddy-source-0.2.6.zip -o "$src"
  echo "375c0ec58fe740c9a1232867ec60c3ea4cbeee8802b3a940cc6d4a49f889a2f3  $src" | sha256sum -c -
  unzip -p "$src" "MyZeddy-0.2.6/$wheel" > "$wheel"
fi
echo "1ca73f16e9492f3d928667a5254e1a409022724ad19f3215014fa0ce03162f2a  $wheel" | sha256sum -c -
export ZEDDY_PYTHON=$(command -v python3)
gradle --no-daemon -PpublicPair :pet:assembleRelease :school:assembleRelease
