from pathlib import Path as P
import shutil,subprocess,tempfile,hashlib,zipfile
def sha(f):
 with open(f,'rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def run(action,root,fail=False):
 z=next(P('.').glob('YT5760B-*'+action+'-OrangeFox.zip')).resolve()
 script=zipfile.ZipFile(z).read('META-INF/com/google/android/update-binary').decode()
 part=script[script.index('cat > "$scratch/list"'):].split('recovery_hash=$(digest /dev/block/by-name/recovery)')[0]
 assert '/dev/block' not in part and 'mount ' not in part
 prefix="""set -eu
fail(){ echo "$*" >&2; exit 1; }
say(){ :; }
idle(){ :; }
digest(){ result=$(sha256sum "$1") || return 1; echo "${result%% *}"; }
system=$PWD/system.img
vendor=$PWD/vendor.img
scratch=$PWD
zip=$1
"""
 prefix+='fast='+str(P('../fastverify/hosthash').resolve())+'\ndigest(){ "$fast" "$1"; }\n'
 a=subprocess.run(['sh' ,'-c',prefix+part,'test',str(z)],cwd=root,capture_output=True,text=True)
 if fail: assert a.returncode!=0 and 'Unexpected system range 0' in a.stderr,a.stderr
 else: assert a.returncode==0,a.stderr
 print(action,'rejected changed input' if fail else 'rehearsed',flush=True)
with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
 root=P(tmp)
 assert shutil.disk_usage(root).free>4500000000
 for n,f in [('system','../r41hal2/R32.system.img'),('vendor','../r41hal2/R32.vendor.img')]:shutil.copyfile(f,root/(n+'.img'))
 with (root/'system.img').open('r+b') as f:
  x=f.read(1);f.seek(0);f.write(bytes([x[0]^1]))
 run('install',root,True)
 with (root/'system.img').open('r+b') as f:f.write(x)
 run('preflight',root)
 run('install',root)
 for n,line in zip(('system','vendor'),P('R32.sha256').read_text().splitlines()):assert sha(root/(n+'.img'))==line.split()[0]
 run('rollback',root)
 for n,line in zip(('system','vendor'),P('R25m.sha256').read_text().splitlines()):assert sha(root/(n+'.img'))==line.split()[0]
 print('R42 and current R25m images verified byte for byte')
