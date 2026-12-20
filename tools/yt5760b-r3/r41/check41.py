from pathlib import Path as P
import re,subprocess
s=P('sys/system/lib64')
v=P('ven')
def read(opt,p):return subprocess.check_output(['readelf',opt,'-W',p],text=True)
seen={}
def walk(p):
 if p.name in seen:return
 assert 'AArch64' in read('-h',p),p
 seen[p.name]=p
 for soname in re.findall(r'NEEDED.*?\[(.*?)\]',read('-d',p)):
  q=next((x/soname for x in [P('sys/odm/yt5760b-gpu/lib64'),v/'lib64',s/'vndk-28',s/'vndk-sp-28',s,s.parent/'apex/com.android.runtime.release/lib64/bionic'] if (x/soname).exists()),None)
  assert q,(p,soname)
  walk(q)
walk(v/'bin/hw/wpa_supplicant')
defined=set()
need={}
for p in seen.values():
 for line in read('--dyn-syms',p).splitlines():
  f=line.split()
  if len(f)<8 or not f[0].endswith(':'):continue
  name=f[7]
  if f[6]!='UND' and f[4] in ['GLOBAL','WEAK'] and f[5] in ('DEFAULT','PROTECTED'):
   defined.add(name.replace('@@','@'))
   if '@@' in name:defined.add(name.split('@')[0])
  elif f[6]=='UND' and f[4]=='GLOBAL':need.setdefault(p,set()).add(name)
for p,names in need.items():
 diff=names-defined
 assert not diff,(p,len(diff),sorted(diff)[:4])
assert 'android.hardware.wifi.supplicant@1.2.so' in seen
print(len(seen),'ARM64 objects, strong imports resolved including symbol versions')
exe=(v/'bin/hw/wpa_supplicant').read_bytes()
for feature in [b'SAE:',b'OWE:',b'DPP:',b'P2P-GROUP-STARTED',b'WPA-PSK',b'android.hardware.wifi.supplicant@1.2']:
 assert feature in exe,feature
print('Backport feature strings verified')
