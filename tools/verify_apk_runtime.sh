#!/bin/bash
# Extract the actual APK assets and test them; never install or train a model.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
N="$ROOT/../zeddybase-android-numpy224"
D="$(mktemp -d "$N/apk-qa-XXXXXX")"
trap 'rm -rf "$D"' EXIT
python3 - "$ROOT" "$D" <<'PY'
import io,sys,zipfile,shutil,hashlib,os
from pathlib import Path
root,d=map(Path,sys.argv[1:]); app=d/'pet/src/main/python'; assets=d/'pet/src/main/assets'; req=d/'requirements'
for p in (app,assets,req,d/'tests',d/'tmp'):p.mkdir(parents=True)
with zipfile.ZipFile(os.environ.get('APK_PATH',root/'pet/build/outputs/apk/debug/pet-debug.apk')) as z:
    for f in ('assets/chaquopy/requirements-common.imy','assets/chaquopy/requirements-arm64-v8a.imy'):
        with zipfile.ZipFile(io.BytesIO(z.read(f))) as a:a.extractall(req)
    with zipfile.ZipFile(io.BytesIO(z.read('assets/chaquopy/app.imy'))) as a:
        assert {'mobile_sequence.pyc','mobile_transactions.pyc','mobile_exam.pyc','mobile_backup.pyc','mobile_preferences.pyc','mobile_observatory.pyc','mobile_exam_builder.pyc','mobile_hardware.pyc'} <= set(a.namelist()), 'stale APK: sequence module missing'
        a.extractall(app)
    for f in ('runtime.zip','runtime.sha256'):
        b=z.read('assets/'+f); assert b==(root/'pet/src/main/assets'/f).read_bytes(), 'stale payload'
        (assets/f).write_bytes(b)
for f in ('test_mobile_publication.py','test_mobile_hardware.py','test_portable.py','test_mobile_controls.py','test_mobile_xray_fixture.py','test_mobile_sequence.py','test_mobile_transactions.py','test_mobile_sequence_integration.py','test_mobile_backup.py','test_mobile_preferences.py','test_manual_birth.py','test_mobile_choice_exams.py'):
    shutil.copyfile(root/'tests'/f,d/'tests'/f)
print('APK asset verification PASS: actual compiled application modules and exact runtime payload')
PY
P="/proc/$$/root$N"
Q="/proc/$$/root$D"
probe() {
 chroot /proc/1/root /system/bin/env "TMPDIR=$Q/tmp" "LD_LIBRARY_PATH=$Q/requirements/chaquopy/lib:$P/target/jniLibs/arm64-v8a" "$P/embedded-probe" "$P/target/stdlib-pyc.zip" "$P/target/lib-dynload/arm64-v8a" "$Q/requirements" "$1"
}
probe "$P/probe-numpy.py" > "$D/numeric.json"
python3 - "$N/pit-numeric.json" "$D/numeric.json" <<'PY'
import json,sys
a,b=[json.load(open(p)) for p in sys.argv[1:]]
assert a['numpy']==b['numpy']=='2.2.4'
assert a['results']==b['results']
print(f"PASS: {len(a['results'])}/{len(a['results'])} bit-exact APK numerical fixtures; Python PIT {a['python']}, APK {b['python']}")
PY
for f in test_mobile_publication.py test_mobile_hardware.py test_mobile_choice_exams.py test_manual_birth.py test_portable.py test_mobile_controls.py test_mobile_xray_fixture.py test_mobile_sequence.py test_mobile_transactions.py test_mobile_sequence_integration.py test_mobile_backup.py test_mobile_preferences.py; do
 echo "==== $f (actual APK bytecode)"
 probe "$Q/tests/$f"
done
