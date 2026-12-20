from pathlib import Path as P
import hashlib,os,re,stat,sys
import xml.etree.ElementTree as ET
target=P('ven')
patch=sys.argv[1:]==['patch']
root=target if patch else P('original')
changes={}
def put(rel,data):
 p=target/rel
 assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1
 if patch:p.write_bytes(data)
 assert p.read_bytes()==data
 changes[rel]=hashlib.sha256(data).hexdigest()
rel='etc/vintf/manifest.xml'
s=(root/rel).read_text()
def block(name):
 pattern=r'    <hal format="hidl">\n        <name>'+re.escape(name)+r'</name>\n.*?</hal>\n'
 a=re.findall(pattern,s,re.S)
 assert len(a)==1
 return a[0]
std=block('android.hardware.wifi.supplicant')
mtk=block('vendor.mediatek.hardware.wifi.supplicant')
assert std.count('1.1')==2 and 'ISupplicant' in mtk and '<version>2.0</version>' in mtk
# The new process implements the Android interfaces only.
s=s.replace(std,std.replace('1.1','1.2')).replace(mtk,'')
assert ET.fromstring(s).find("./hal[name='android.hardware.wifi.supplicant']/version").text=='1.2'
put(rel,s.encode())
rel='etc/init/hw/init.connectivity.rc'
s=(root/rel).read_bytes()
line,=[l for l in s.splitlines(True) if b'interface android.hardware.wifi.supplicant@1.1::ISupplicant default' in l]
assert b'@1.2::ISupplicant' not in s and b'-g@android:wpa_wlan0' in s
put(rel,s.replace(line,line+line.replace(b'1.1',b'1.2')))
rel='bin/hw/wpa_supplicant'
assert (root/rel).read_bytes()[4]==1 and P('wifi/bin/wpa_supplicant').read_bytes()[4]==2
put(rel,P('wifi/bin/wpa_supplicant').read_bytes())
files=list(P('wifi/lib64').glob('*.so'))
assert {p.name for p in files}=={'android.hardware.wifi.supplicant@1.2.so','libkeystore-engine-wifi-hidl.so','libkeystore-wifi-hidl.so'}
for f in [None]+files:
 p=target/'lib64'
 if f:p=p/f.name
 mode=0o644 if f else 0o755
 label=b'u:object_r:vendor_file:s0\0'
 if patch:
  if f:
   with p.open('xb') as out:out.write(f.read_bytes())
  else:p.mkdir()
  p.chmod(mode)
  os.setxattr(p,'security.selinux',label)
 st=p.lstat()
 assert (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(0,0,mode)
 assert os.getxattr(p,'security.selinux')==label
 if f:assert p.read_bytes()==f.read_bytes()
if not patch:
 exec(P('manifest.inc').read_text().split('a,b=manifest')[0])
 a,b=manifest(root),manifest(target)
 assert b.keys()-a.keys()=={'lib64'}|{'lib64/'+p.name for p in files}
 assert not a.keys()-b.keys() and all(a[k][0]==b[k][0] for k in a)
 assert {k for k in a if a[k]!=b[k]}==set(changes)
 print('Preserved all original metadata and verified',len(b),'paths',changes)
