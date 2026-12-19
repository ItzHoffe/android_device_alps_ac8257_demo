from pathlib import Path as P
import os,stat,hashlib,sys
d=P('../review3')
changes={
'etc/selinux/precompiled_sepolicy':(d/'base.bin',d/'audio.bin'),
'etc/selinux/vendor_sepolicy.cil':(d/'base.cil',d/'vendor-test.cil')}
for name,(old,new) in changes.items():
 p=P('ven')/name
 assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and os.getxattr(p,'security.selinux')
 assert (P('orig')/name).read_bytes()==old.read_bytes()
 if sys.argv[2]=='patch':
  assert p.read_bytes()==old.read_bytes()
  p.write_bytes(new.read_bytes())
 assert p.read_bytes()==new.read_bytes()
if sys.argv[2]=='patch':sys.exit(0)
def manifest(root):
 result={}
 for f in root.rglob('*'):
  s=f.lstat()
  meta=(s.st_mode,s.st_uid,s.st_gid,{k:os.getxattr(f,k,follow_symlinks=False) for k in os.listxattr(f,follow_symlinks=False)})
  h=None
  if stat.S_ISREG(s.st_mode):
   with f.open('rb') as stream:h=hashlib.file_digest(stream,'sha256').digest()
  elif stat.S_ISLNK(s.st_mode):h=os.readlink(f)
  result[str(f.relative_to(root))]=(meta,h)
 return result
a,b=manifest(P('orig')),manifest(P('ven'))
assert a.keys()==b.keys()
assert all(a[k][0]==b[k][0] for k in a)
assert {k for k in a if a[k]!=b[k]}==set(changes)
print(len(a),'vendor paths verified',list(changes))
