from pathlib import Path as P
import os,sys,stat,hashlib,xml.etree.ElementTree as ET
feature='android.hardware.usb.host'
src=P('..')/(feature+'.xml')
rel=P('system/etc/permissions')/src.name
dst=P('patched')/rel
ref=dst.with_name('com.android.future.usb.accessory.xml')
def metadata(f):
 s=f.lstat()
 return (s.st_mode,s.st_uid,s.st_gid,{k:os.getxattr(f,k,follow_symlinks=False) for k in os.listxattr(f,follow_symlinks=False)})
def scan(root):
 found=[]
 for tree in [P(root)/'system',P(root)/'system/product',P('vendor')]:
  if tree.is_symlink():continue
  for sub in ['permissions','sysconfig']:
   for f in (tree/'etc'/sub).glob('*.xml'):
    if f.is_symlink() or feature.encode() not in f.read_bytes():continue
    for node in ET.parse(f).getroot():
     if node.get('name')==feature:found.append((f,node.tag))
 return found
assert not scan('original')
assert ET.parse(src).getroot().tag=='permissions'
assert not ref.is_symlink() and metadata(ref)[:3]==(0o100644,0,0)
assert os.getxattr(ref,'security.selinux').rstrip(b'\0')==b'u:object_r:system_file:s0'
if len(sys.argv)==1:
 assert not scan('patched') and not dst.is_symlink() and not dst.exists()
 assert dst.parent.resolve().is_relative_to(P('patched').resolve())
 with dst.open('xb') as f:f.write(src.read_bytes())
 dst.chmod(0o644)
 os.setxattr(dst,'security.selinux',os.getxattr(ref,'security.selinux'))
else:
 def manifest(root):
  result={}
  for f in root.rglob('*'):
   s=f.lstat()
   h=None
   if stat.S_ISREG(s.st_mode):
    with f.open('rb') as stream:h=hashlib.file_digest(stream,'sha256').digest()
   elif stat.S_ISLNK(s.st_mode):h=os.readlink(f)
   result[f.relative_to(root)]=(metadata(f),h)
  return result
 a=manifest(P('original')); b=manifest(P('patched'))
 assert b.keys()-a.keys()=={rel}
 del b[rel]
 assert a==b
 print('Unchanged paths',len(a))
assert scan('patched')==[(dst,'feature')]
assert dst.read_bytes()==src.read_bytes() and metadata(dst)==metadata(ref)
print(dst,metadata(dst))
