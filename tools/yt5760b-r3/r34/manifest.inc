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
