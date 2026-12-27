from pathlib import Path
import zipfile,hashlib,base64,csv,io
root=Path.cwd();stage=root/'staged-candidate/usr/local/lib/python3/dist-packages';src=root/'numpy-2.2.4'
dist='numpy-2.2.4.dist-info';tag='cp313-cp313-android_26_arm64_v8a'
files={}
for f in sorted((stage/'numpy').rglob('*')):
    if f.is_file() and '__pycache__' not in f.parts and f.suffix!='.pyc':
        files[f.relative_to(stage).as_posix()]=f.read_bytes()
files[dist+'/METADATA']=(src/'PKG-INFO').read_bytes()
files[dist+'/WHEEL']=f'Wheel-Version: 1.0\nGenerator: Zeddybase isolated vendored Meson cross-build\nRoot-Is-Purelib: false\nTag: {tag}\n'.encode()
files[dist+'/licenses/LICENSE.txt']=(src/'LICENSE.txt').read_bytes()
ndk=Path('/opt/pit-dev-tools/android-ndk-r29')
files[dist+'/licenses/NDK-NOTICE']=(ndk/'NOTICE').read_bytes()
files[dist+'/licenses/NDK-NOTICE.toolchain']=(ndk/'NOTICE.toolchain').read_bytes()
files['chaquopy/lib/libc++_shared.so']=(root/'target/jniLibs/arm64-v8a/libc++_shared.so').read_bytes()
buf=io.StringIO();w=csv.writer(buf,lineterminator='\n')
for n,b in sorted(files.items()):w.writerow((n,'sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('='),len(b)))
w.writerow((dist+'/RECORD','',''));files[dist+'/RECORD']=buf.getvalue().encode()
out=root/f'numpy-2.2.4-{tag}.whl'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for n,b in sorted(files.items()):
        i=zipfile.ZipInfo(n,date_time=(2025,3,16,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    for n,b in files.items():assert z.read(n)==b
print(out.name,len(files),out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
