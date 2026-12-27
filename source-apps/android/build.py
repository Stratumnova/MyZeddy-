#!/usr/bin/env python3
"""Build both independent previews. Does not install or start either application."""
from pathlib import Path
import os,secrets,subprocess,zipfile,tempfile,shutil
ROOT=Path(__file__).resolve().parent
SDK=Path('/opt/pit-dev-tools/android-sdk');ANDROID=SDK/'platforms/android-36/android.jar';BT=SDK/'build-tools/36.0.0'
SIGN=Path('/var/local/pit/control/zeddybase-companion-signing');OUT=ROOT/'output'
def run(*args): subprocess.run([str(a) for a in args],check=True)
def main():
    SIGN.mkdir(mode=0o700,parents=True,exist_ok=True)
    pw=SIGN/'password.txt';key=SIGN/'companion.jks'
    if not pw.exists(): pw.write_text(secrets.token_hex(32));pw.chmod(0o600)
    if not key.exists():
        run('keytool','-genkeypair','-keystore',key,'-storetype','JKS','-storepass:file',pw,'-keypass:file',pw,'-alias','zeddycompanion','-keyalg','RSA','-keysize','3072','-validity','3650','-dname','CN=Zeddybase Companion')
        key.chmod(0o600)
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='zb-app-build-') as d:
        b=Path(d);classes=b/'classes';dex=b/'dex';classes.mkdir();dex.mkdir()
        run('javac','-encoding','UTF-8','-Xlint:-options','-source','8','-target','8','-bootclasspath',str(ANDROID)+os.pathsep+str(BT/'core-lambda-stubs.jar'),'-d',classes,ROOT/'shared/MainActivity.java')
        run('jar','cf',b/'classes.jar','-C',classes,'.')
        run('java','-Xmx512m','-cp',BT/'lib/d8.jar','com.android.tools.r8.D8','--lib',ANDROID,'--min-api','26','--output',dex,b/'classes.jar')
        for name,out in [('pet','MyZeddy-0.4.1-preview.apk'),('school','ZeddyWorkshop-0.4.1-preview.apk')]:
            unsigned=b/(name+'-unsigned.apk');aligned=b/(name+'-aligned.apk');signed=b/out
            res=Path('/proc/1/root/system/framework/framework-res.apk')
            if not res.is_file(): raise RuntimeError('Android framework resource APK is required by this PIT aapt2 build.')
            compiled=b/(name+'-resources.zip')
            run('aapt2','compile','--dir',ROOT/name/'res','-o',compiled)
            run('aapt2','link','--manifest',ROOT/name/'AndroidManifest.xml','-I',res,'-o',unsigned,compiled)
            with zipfile.ZipFile(unsigned,'a',zipfile.ZIP_DEFLATED) as z:z.write(dex/'classes.dex','classes.dex')
            run('zipalign','-f','4',unsigned,aligned)
            run('apksigner','sign','--ks',key,'--ks-key-alias','zeddycompanion','--ks-pass','file:'+str(pw),'--out',signed,aligned)
            run('apksigner','verify',signed)
            shutil.copyfile(signed,OUT/out);print('BUILT',OUT/out,(OUT/out).stat().st_size,flush=True)
if __name__=='__main__':main()
