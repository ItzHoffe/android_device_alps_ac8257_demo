from pathlib import Path as P
import hashlib,stat,sys,os
target=P(sys.argv[1])
changes={}
files=[('sys/system/framework/yt5760b-accgps.jar','gps.jar','../r33/gps.jar'),('ven/etc/selinux/vendor_sepolicy.cil','vendor.cil','../r33/vendor.cil'),('ven/etc/selinux/precompiled_sepolicy','policy.bin','../r33/policy.bin')]
for ext in ['jar','art','odex','vdex']:
 name='services.'+ext
 rel='system/framework/'+('' if ext=='jar' else 'oat/arm64/')+name
 files.append(('sys/'+rel,name,'tree/out/target/product/yt5760b/'+rel))
for path,src,old in files:
 p=P(path)
 if target.name!=p.parts[0]:continue
 data=P(src).read_bytes()
 assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and os.getxattr(p,'security.selinux')
 if len(sys.argv)>2:
  assert p.read_bytes()==P(old).read_bytes()!=data
  p.write_bytes(data)
 assert p.read_bytes()==data
 changes[str(p.relative_to(target))]=hashlib.sha256(data).hexdigest()
if len(sys.argv)==2:exec(P('manifest.inc').read_text())
