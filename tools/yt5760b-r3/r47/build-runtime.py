"""Run from Android 10 source root, passing a private output dir with ninja -t commands in cmds."""
from pathlib import Path as P
import subprocess as sp,sys,shlex,hashlib
q=P(sys.argv[1]).resolve()
cmds=(q/'cmds').read_text().splitlines()
src='frameworks/base/core/jni/AndroidRuntime.cpp'
c,=[shlex.split(x)[1:] for x in cmds if x.endswith(' '+src)]
l=shlex.split(cmds[-1])
lib=l[l.index('-o')+1]
assert lib.endswith('/unstripped/libandroid_runtime.so')
assert hashlib.sha256((P(lib).parent.parent/'libandroid_runtime.so').read_bytes()).hexdigest()=='6ad4f9070eb8dec765856b4f1c2611ea33ca406604af0ebd98fdead33aca51a6'
with open('out/soong/build.ninja') as f:
 for x in f:
  if x.strip()==lib+' $' and next(f).strip()==': g.cc.ld $':break
 else:raise ValueError(lib)
 objs=[]
 for x in f:
  x=x.strip().removesuffix(' $')
  if x.startswith('|'):break
  assert x.endswith('.o'),x
  objs.append(x)
assert objs[0]==c[c.index('-o')+1]
s=P(src).read_text()
i=s.index('    parseRuntimeOption("dalvik.vm.usejit",')
j=s.index('    parseRuntimeOption("dalvik.vm.jitprithreadweight"',i)
s=s[:i]+'    addOption("-Xusejit:false");\n'+s[j:]
s='\n'.join(x for x in s.split('\n') if not any('char '+v+'[' in x for v in ['usejitOptsBuf','jitmaxsizeOptsBuf','jitinitialsizeOptsBuf','jitthresholdOptsBuf','jitpthreadpriorityOptsBuf','useJitProfilesOptsBuf']))
(q/'AndroidRuntime.cpp').write_text(s)
for k,n in [('-o','runtime.o'),('-MF','runtime.d')]:c[c.index(k)+1]=str(q/n)
c[-1]=str(q/'AndroidRuntime.cpp')
sp.run(c,check=True)
objs[0]=str(q/'runtime.o')
l[l.index('@'+lib+'.rsp'):l.index('@'+lib+'.rsp')+1]=objs
l[l.index('-o')+1]=str(q/'runtime.so')
sp.run(l,check=True)
sp.run([str(P(c[0]).parent/'llvm-strip'),'--strip-all',str(q/'runtime.so'),'-o',str(q/'libandroid_runtime.so')],check=True)
