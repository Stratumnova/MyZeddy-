"""PIT-only instrumentation driver. Apps/test APKs must already be installed. Does not train."""
import os,subprocess,sys
from pathlib import Path
pid=subprocess.check_output(['pgrep','-f','^zygote64$'],text=True).splitlines()[0]
env=dict(os.environ)
for item in Path('/proc',pid,'environ').read_bytes().split(bytes([0])):
    if b'=' not in item:continue
    k,v=item.split(b'=',1)
    if k.startswith(b'ANDROID_') or k in (b'BOOTCLASSPATH',b'DEX2OATBOOTCLASSPATH',b'SYSTEMSERVERCLASSPATH'):
        env[k.decode()]=v.decode()
env['PATH']='/system/bin:/system/xbin:/vendor/bin'
for app in ('pet','school'):
    r=subprocess.run(['/usr/sbin/chroot','/proc/1/root','/system/bin/am','instrument','-w','-r',*(['-e','restoreStaged','true'] if app=='pet' and '--restore-staged' in sys.argv else []),*(['-e','stageBirth','true'] if app=='pet' and '--stage-birth' in sys.argv else []),'com.thepit.zeddybase.standalone.'+app+'.test/com.thepit.zeddycompanion.StandaloneSmoke'],env=env,timeout=60,capture_output=True,text=True)
    print(r.stdout,r.stderr,sep='',end='',flush=True)
    if r.returncode or 'INSTRUMENTATION_CODE: -1' not in r.stdout or 'stream=PASS:' not in r.stdout:raise SystemExit('Instrumentation not verified: '+app)
print('DEVICE_QA_EXIT=0')
