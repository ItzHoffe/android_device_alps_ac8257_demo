import re,pathlib,subprocess,hashlib,os
P=pathlib.Path
r=P(os.environ['R'])
cmd=(r/'cmd').read_text().splitlines()
def run(s):subprocess.run(['/bin/bash','-ec',s],check=True)
cc=next(s for s in cmd if s.endswith(' system/core/init/selinux.cpp'))
link=cmd[46]
strip=cmd[47]
assert 'libinit.a' in link and 'strip.sh' in strip
rsp=re.search(r'@(\S+)',link)[1]
out=P(rsp[:-4])
objects=list(out.parent.parent.glob('obj/**/*.o'))
print(objects,flush=True)
assert objects and len(objects)<6
src=cc.split(' -o ')[1].split()[0]
for mode in ('baseline','enforcing'):
 d=r/mode;d.mkdir(exist_ok=True)
 c=cc.replace(src,str(d/'selinux.o'))
 if mode=='enforcing':c=c.replace('-DALLOW_PERMISSIVE_SELINUX=1','-DALLOW_PERMISSIVE_SELINUX=0')
 run(c)
 if mode=='baseline':assert P(src).read_bytes()==(d/'selinux.o').read_bytes()
 lib=re.search(r' (\S+/libinit.a) ',link)[1]
 import shutil
 shutil.copyfile(lib,d/'libinit.a')
 run('prebuilts/clang/host/linux-x86/clang-r353983c1/bin/llvm-ar rcsD '+str(d/'libinit.a')+' '+str(d/'selinux.o'))
 run(link.replace('@'+rsp,' '.join(map(str,objects))).replace(str(out),str(d/'init.full')).replace(lib,str(d/'libinit.a')))
 run(strip.replace(str(out),str(d/'init.full')).replace(str(out.parent.parent/'init'),str(d/'init')))
 print(mode,hashlib.sha256((d/'init').read_bytes()).hexdigest())
