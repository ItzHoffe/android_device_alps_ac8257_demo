import ctypes as c
from pathlib import Path
import tempfile
lib=c.CDLL('libsepol.so.2')
db=c.c_void_p()
lib.sepol_policydb_from_image.argtypes=[c.c_void_p,c.c_char_p,c.c_size_t,c.c_void_p]
lib.sepol_kernel_policydb_to_cil.argtypes=[c.c_void_p,c.c_void_p]
io=c.CDLL(None)
io.fopen.argtypes=[c.c_char_p,c.c_char_p]
io.fopen.restype=c.c_void_p
io.fclose.argtypes=[c.c_void_p]
def cil(name):
 data=Path(name).read_bytes()
 assert lib.sepol_policydb_create(c.byref(db))==0
 assert lib.sepol_policydb_from_image(None,data,len(data),db)==0
 with tempfile.TemporaryDirectory() as d:
  file=Path(d)/'rules'
  f=io.fopen(bytes(file),b'w')
  assert f
  assert lib.sepol_kernel_policydb_to_cil(f,db)==0
  assert io.fclose(f)==0
  lib.sepol_policydb_free(db)
  return set(file.read_text().splitlines())
a=cil("base.bin")
b=cil("sched.bin")
print(len(a-b),len(b-a))
for line in sorted(a^b)[:5]:print(line[:150])
import re
root='/devices/platform/bootdevice/mmc_host/mmc0/mmc0:0001/block/mmcblk0/queue/'
def label(policy,path):
 matches=[(m[1],m[2]) for line in policy if (m:=re.match(r'\(genfscon sysfs "([^"]+)" \(u object_r (\S+)',line)) and path.startswith(m[1])]
 return max(matches,key=lambda pair:len(pair[0]))[1] if matches else 'sysfs'
assert not a-b and len(b-a)==1
p=root+'scheduler'
assert label(a,p)=='sysfs_mmcblk' and label(b,p)=='sysfs_io_sched_tuneable'
for leaf in ('nr_requests','read_ahead_kb','rotational','iosched'):
 assert label(a,root+leaf)==label(b,root+leaf)=='sysfs_mmcblk'
assert label(a,'/devices/platform/leds-ac8x/leds/lcd-backlight/brightness')==label(b,'/devices/platform/leds-ac8x/leds/lcd-backlight/brightness')=='sysfs_leds'
