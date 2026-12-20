from pathlib import Path as P
import re,sys,stat,hashlib,os,subprocess
from xml.etree import ElementTree as ET
target=P('ven')
patch=sys.argv[1:]==['patch']
dry=sys.argv[1:]==['dry']
root=target if patch or dry else P('original')
changes={}
added=set()
def put(rel,data):
 p=target/rel
 assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1
 if patch:p.write_bytes(data)
 if not dry:assert p.read_bytes()==data
 changes[str(rel)]=hashlib.sha256(data).hexdigest()
def extra(path,data=None):
 added.add(str(path))
 p=target/path
 if dry:return
 label=b'u:object_r:vendor_file:s0\0'
 mode=0o755 if data is None else 0o644
 if patch:
  if data is None:p.mkdir()
  else:
   with p.open('xb') as f:f.write(data)
  p.chmod(mode)
  os.setxattr(p,'security.selinux',label)
 st=p.lstat()
 assert (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(0,0,mode)
 assert os.getxattr(p,'security.selinux')==label
 if data is not None:assert p.read_bytes()==data
rel='etc/vintf/manifest.xml'
s=(root/rel).read_text()
for name,ver in [('android.hardware.wifi','1.2'),('android.hardware.wifi.hostapd','1.0'),('vendor.mediatek.hardware.wifi.hostapd',None)]:
 pattern=r'    <hal format="hidl">\n        <name>'+re.escape(name)+r'</name>\n.*?</hal>\n'
 block,=re.findall(pattern,s,re.S)
 if ver:assert block.count(ver)==2,block
 s=s.replace(block,block.replace(ver,'1.'+str(int(ver[-1])+1)) if ver else '')
ET.fromstring(s)
put(rel,s.encode())
def read(opt,p):return subprocess.check_output(['readelf',opt,'-W',p],text=True)
for exe,rc,lib,arch,interface in [
 ('android.hardware.wifi@1.0-service-mediatek','android.hardware.wifi@1.0-service-mediatek.rc','lib','ARM','android.hardware.wifi@1.3.so'),
 ('hostapd','hostapd.android.rc','lib64','AArch64','android.hardware.wifi.hostapd@1.1.so')]:
 build=P('upper/out/target/product/yt5760b/vendor/bin/hw')/exe.removesuffix('-mediatek')
 private=P(lib)/'yt41wifi'
 def routed(obj):
  import tempfile
  with tempfile.TemporaryDirectory() as d:
   t=P(d)/obj.name
   t.write_bytes(obj.read_bytes())
   rp='/vendor/'+str(private)
   subprocess.run(['elf/usr/bin/patchelf','--set-rpath',rp,t],check=True)
   before=read('-d',obj)
   after=read('-d',t)
   assert '(RUNPATH)' in after and '['+rp+']' in after
   for tag in ['NEEDED','SONAME','6000000f','60000010','6fffe000','6fffe001','6fffe003']:
    assert [l for l in before.splitlines() if tag in l]==[l for l in after.splitlines() if tag in l],obj
   def symbols(p):return re.sub(r'(DEFAULT|PROTECTED|HIDDEN)\s+\d+ ',r'\1 IDX ',read('--dyn-syms',p))
   assert symbols(obj)==symbols(t),obj
   return t.read_bytes()
 put('bin/hw/'+exe,routed(build))
 rel='etc/init/'+rc
 lines=(root/rel).read_text().splitlines(True)
 i,=[i for i,l in enumerate(lines) if l.startswith('service ') and '/vendor/bin/hw/'+exe in l]
 private=P(lib)/'yt41wifi'
 extra(private)

 if exe=='hostapd':
  base,=[l for l in lines if 'interface android.hardware.wifi.hostapd@1.0::IHostapd' in l]
  lines.insert(lines.index(base)+1,base.replace('@1.0','@1.1'))
  put(rel,''.join(lines).encode())
 s=P('sys/system')/lib
 seen={}
 def walk(p):
  if p.name in seen:return
  assert re.search(r'Machine:\s+'+arch+r'\s*$',read('-h',p),re.M),p
  seen[p.name]=p
  for soname in re.findall(r'NEEDED.*?\[(.*?)\]',read('-d',p)):
   q=next((x/soname for x in [s/'vndk-29',s/'vndk-sp-29',root/lib,s,s.parent/'apex/com.android.runtime.release'/lib/'bionic'] if (x/soname).exists()),None)
   assert q,(p,soname)
   if (q.parent.name.endswith('-29') or soname=='libcgrouprc.so') and str(private/soname) not in added:extra(private/soname,routed(q))
   walk(q)
 walk(build)
 assert interface in seen
 if lib=='lib':assert seen['libwifi-hal.so']==root/lib/'libwifi-hal.so'
 defined=set()
 need={}
 for p in seen.values():
  for line in read('--dyn-syms',p).splitlines():
   f=line.replace('<OS specific>: 10','IFUNC').split()
   if len(f)<8 or not f[0].endswith(':'):continue
   name=f[7]
   if f[6]!='UND' and f[4] in ['GLOBAL','WEAK'] and f[5] in ('DEFAULT','PROTECTED'):
    defined.add(name.replace('@@','@'))
    if '@@' in name:defined.add(name.split('@')[0])
   elif f[6]=='UND' and f[4]=='GLOBAL':need.setdefault(p,set()).add(name)
 for p,names in need.items():
  diff=names-defined
  assert not diff,(p,len(diff),sorted(diff)[:5])
 print(exe,len(seen),'objects verified',*[str(p) for p in seen.values()])
if not patch and not dry:
 exec(P('manifest.inc').read_text().split('a,b=manifest')[0])
 a,b=manifest(root),manifest(target)
 assert b.keys()-a.keys()==added
 assert not a.keys()-b.keys() and all(a[k][0]==b[k][0] for k in a)
 assert {k for k in a if a[k]!=b[k]}==set(changes)
 print('HAL file audit passed',len(b),changes)
