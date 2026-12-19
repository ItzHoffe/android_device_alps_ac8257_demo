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
b=cil("wmt.bin")
print(len(a-b),len(b-a))
for line in sorted(a^b)[:5]:print(line[:150])
assert a-b=={'(allow vendor_init wmtdetect_device (chr_file (setattr)))'}
assert b-a=={'(allow vendor_init wmtdetect_device (chr_file (getattr setattr)))'}
