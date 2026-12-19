from pathlib import Path as P
import hashlib,os
assert not P('system/system/bin/usbdaemon').exists()
f=P('vendor/etc/selinux/vendor_file_contexts')
x=b'/system/bin/usbdaemon\t\tu:object_r:usbdaemon_exec:s0\n'
assert f.read_bytes().count(x)==1
meta=lambda f:(f.stat().st_mode,f.stat().st_uid,f.stat().st_gid,os.getxattr(f,'security.selinux'))
def replace(f,b):
 m=meta(f);f.write_bytes(b);assert m==meta(f)
replace(f,f.read_bytes().replace(x,b''))
s=P('system/system/etc/selinux')
v=f.parent
d=v/'precompiled_sepolicy.plat_and_mapping.sha256'
a=s/'plat_sepolicy_and_mapping.sha256'
for ver,path in [('28.0',d),('29.0',a)]:
 assert path.read_text().strip()==hashlib.sha256((s/'plat_sepolicy.cil').read_bytes()+(s/('mapping/'+ver+'.cil')).read_bytes()).hexdigest()
assert (s/'mapping/28.0.cil').read_bytes()==P('../policy/28.0.cil').read_bytes()
assert (s/'mapping/29.0.cil').read_bytes()==P('29.cil').read_bytes()
assert (v/'precompiled_sepolicy').read_bytes()==P('next.bin').read_bytes()
replace(d,a.read_bytes())
