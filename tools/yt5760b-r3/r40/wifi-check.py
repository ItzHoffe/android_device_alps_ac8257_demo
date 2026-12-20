from pathlib import Path as P
import re,subprocess
s=P('sy39/system/lib64')
v=P('upper/out/target/product/yt5760b/vendor')
def read(opt,p):return subprocess.check_output(['readelf',opt,'-W',p],text=True)
seen={}
def walk(p):
 if p.name in seen:return
 seen[p.name]=p
 for soname in re.findall(r'NEEDED.*?\[(.*?)\]',read('-d',p)):
  q=next((x/soname for x in [v/'lib64',s/'vndk-28',s/'vndk-sp-28',s,s.parent/'apex/com.android.runtime.release/lib64/bionic'] if (x/soname).exists()),None)
  if not q and soname=='android.hardware.wifi.supplicant@1.2.so':q=s/'vndk-29'/soname
  if q:walk(q)
  else:print('missing',soname)
walk(v/'bin/hw/wpa_supplicant')
defined=set()
need={}
for p in seen.values():
 for line in read('--dyn-syms',p).splitlines():
  f=line.split()
  if len(f)<8 or not f[0].endswith(':'):continue
  name=f[7].split('@')[0]
  if f[6]!='UND':defined.add(name)
  elif f[4]=='GLOBAL':need.setdefault(p, set()).add(name)
for p,names in need.items():
 diff=names-defined
 if diff:print(p.name,len(diff),sorted(diff)[:3])
print(len(seen),'objects')
