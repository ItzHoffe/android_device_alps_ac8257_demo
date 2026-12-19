from pathlib import Path as P
import os,hashlib
def write(path,b):
 f=P(path)
 def meta():
  s=f.stat()
  assert s.st_nlink==1 and not f.is_symlink() and f.is_file()
  return s.st_mode,s.st_uid,s.st_gid,{a:os.getxattr(f,a) for a in os.listxattr(f)}
 m=meta()
 assert 'security.selinux' in m[-1]
 f.write_bytes(b)
 assert f.read_bytes()==b and m==meta()
 print(f,hashlib.sha256(b).hexdigest())
assert P('system/system/bin/init').read_bytes()==P('baseline/init').read_bytes()
assert P('vendor/etc/selinux/precompiled_sepolicy').read_bytes()==P('../r25.bin').read_bytes()
write('system/system/bin/init',P('enforcing/init').read_bytes())
v=P('vendor/etc/selinux')
for a,b in [('combined.cil','plat_pub_versioned.cil'),('next.vendor.cil','vendor_sepolicy.cil'),('next.bin','precompiled_sepolicy')]:
 write(v/b,P(a).read_bytes())
# Exact legacy AGPS endpoints. The vendor daemons already use agpsd_data_file.
fc=v/'vendor_file_contexts'
assert b'/data/agps_supl' not in fc.read_bytes()
names=['/data/agps_supl','/data/agps_supl/agps_to_mnl','/data/agps_supl/mnl_to_agps','/data/agps_supl/wifi_2_agps']
write(fc,fc.read_bytes()+b'\n'+''.join(n+'    u:object_r:agpsd_data_file:s0\n' for n in names).encode())
rc=P('vendor/etc/init/mtk_agpsd.rc')
a=b'    mkdir /data/agps_supl 0771 gps system\n'
assert rc.read_bytes().count(a)==1
write(rc,rc.read_bytes().replace(a,a+b'    restorecon /data/agps_supl\n'))
