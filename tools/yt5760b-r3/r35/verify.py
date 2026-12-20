from pathlib import Path as P
import hashlib,stat,sys,os,xml.etree.ElementTree as ET
target=P(sys.argv[1])
changes={}
def sha(b):return hashlib.sha256(b).hexdigest()
def swap(rel,old,new):
 p=target/rel
 assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and os.getxattr(p,'security.selinux')
 assert new!=old
 if len(sys.argv)>2:
  assert p.read_bytes()==old
  p.write_bytes(new)
 assert p.read_bytes()==new
 changes[rel]=sha(new)
if target.name=='sys':
 for ext in ('jar','art','odex','vdex'):
  f='services.'+ext
  swap('system/framework/'+('' if ext=='jar' else 'oat/arm64/')+f,P('../r34',f).read_bytes(),P(f).read_bytes())
else:
 assert target.name=='ven'
 for rel,f in [('vendor_sepolicy.cil','vendor.cil'),('precompiled_sepolicy','policy.bin')]:
  swap('etc/selinux/'+rel,P('../r34',f).read_bytes(),P(f).read_bytes())
if len(sys.argv)==2:exec(P('manifest.inc').read_text())
