from pathlib import Path as P
import os,stat,hashlib,sys
expected={
  "sys/odm/yt5760b-init.ac8257.rc": "7b4eeef1997975916d621fbc8bcc4c6573fede01d919dbfcc6cb1aa0bf31cea1",
  "sys/system/etc/init/lineage-system.rc": "465e59a950b77e864359b0c65bb1121a38248d644eb7f760c3b170862401d4a8",
  "ven/etc/init/init.volte_imsm_93.rc": "5e164fdf1395e3e0e9187198a4ab540b868fe83d6fc88133cc082e4552c3b127"
}
assert len(expected)==3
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
if target.name=='ven':
 ims=(target/'etc/init/init.volte_imsm_93.rc').read_text()
 assert ims.count('wait /only_for_timeout 1')==1
 assert 'on property:vendor.mtk.md1.status=ready\n    restart volte_imsm_93\n    wait /only_for_timeout 1\n' in ims
 print('Confirmed one-second delay after modem ready')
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
