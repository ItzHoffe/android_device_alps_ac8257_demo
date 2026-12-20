from pathlib import Path as P
import os,stat,hashlib,sys
expected={
  "sys/odm/yt5760b-init.ac8257.rc": "047e9e370751cbff244cb8ab0a38bc1f04c84d77bf70d741e50de7ca1d149fb1",
  "ven/etc/init/atcid.rc": "1d41a7f2d38d7de746c4e92864a1293bfc8cd45c638fe6234203b3a556b9aef5",
  "ven/etc/init/vendor.autochips.hardware.audio@1.0-service.rc": "ec7d1b02708d68eca958f3238590c9b8ce1ab0e5c4f5f07411a4e17dcf88a80b",
  "ven/etc/selinux/precompiled_sepolicy": "d3bf5bdea0aad30a07b900689ca1992ae2ef7bea42205e9cd4b0e41f088dd270"
}
v='ven/etc/selinux/vendor_sepolicy.cil'
expected[v]=hashlib.sha256(P('../review7/vendor-test.cil').read_bytes()).hexdigest()
if sys.argv[1]=='patch':
 for f,digest in expected.items():
  p=P(f)
  assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1
  assert os.getxattr(p,'security.selinux')
  data=(P('candidate')/p).read_bytes()
  assert hashlib.sha256(data).hexdigest()==digest
  p.write_bytes(data)
 sys.exit(0)
target=P(sys.argv[1])
changes={}
for f,digest in expected.items():
 if P(f).parts[0]!=target.name:continue
 assert hashlib.sha256(P(f).read_bytes()).hexdigest()==digest
 changes[str(P(f).relative_to(target))]=digest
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

a,b=manifest(P('original')),manifest(target)
assert a.keys()==b.keys()
assert all(a[k][0]==b[k][0] for k in a)
assert {k for k in a if a[k]!=b[k]}==set(changes)
print(len(a),'paths verified',changes)
