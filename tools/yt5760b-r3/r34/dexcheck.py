from pathlib import Path
from zipfile import ZipFile
from struct import unpack_from
def classes(path):
 names=set()
 with ZipFile(path) as z:
  assert z.testzip()==None
  for key in z.namelist():
   if not key.endswith('.dex'):continue
   b=z.read(key)
   S,T,_,_,_,_,_,_,_,_,C,D=unpack_from('<12I',b,56)
   def u(offset):return unpack_from('<I',b,offset)[0]
   for i in range(C):
    k=u(D+32*i)
    st=u(u(68)+k*4)
    ptr=u(T+4*st)
    while b[ptr]>127:ptr+=1
    names.add(b[ptr+1:b.index(b'\0',ptr+1)])
 return names
old=classes('tree/out/target/product/yt5760b/system/framework/services.jar')
new=classes('services.jar')
print('Classes',len(old),len(new),'removed',len(old-new),'added',len(new-old))
delta=old^new
for name in sorted(delta): print(name.decode())
assert all(b'$$Lambda$GnssLocationProvider$' in n or b'$$Lambda$LocationManagerService$' in n for n in delta)
