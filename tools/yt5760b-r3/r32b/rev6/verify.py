from pathlib import Path as P
import os,stat,hashlib,sys
target=P(sys.argv[1])
name,digest={
 'sys':('odm/yt5760b-init.ac8257.rc','280b6e8da530daa132591bdacb8eabaa4350c4449cbb83acfc43f2df746d30a8'),
 'ven':('etc/init/hw/init.connectivity.rc','391809e3207bd12d1c73374ebc0d9bbf83dd42ad6303a8fbee37dd8c12d093d7')
}[target.name]
assert hashlib.sha256((target/name).read_bytes()).hexdigest()==digest
assert os.getxattr(target/name,'security.selinux')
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
assert {k for k in a if a[k]!=b[k]}=={name}
print(len(a),'paths verified',name,digest)
