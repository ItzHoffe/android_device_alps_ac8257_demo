from pathlib import Path as P
from zipfile import ZipFile
from hashlib import sha256
import subprocess as sp
sp.run(['C:/Program Files/Git/usr/bin/openssl.exe','dgst','-sha256','-verify','../YT5760B-R25/public.pem','-signature','OrangeFox.sig','OrangeFox.sha256'],check=True)
hashes=P('OrangeFox.sha256').read_text().splitlines()
assert len(hashes)==3
for line in hashes:
 h,name=line.split()
 assert sha256(P(name).read_bytes()).hexdigest()==h
 print('Verified',name)
def check(path):
 with ZipFile(path) as z:
  assert z.testzip() is None
  script=z.read('META-INF/com/google/android/update-binary').decode()
  assert 'f676676439aa85c95b32aeafc9bd85164e569d5c4ed97d00b46e44fc1190372c' in script
  rows=[l.split() for l in script.split("<<'LIST'\n")[1].split('\nLIST')[0].splitlines()]
  assert len(rows)==242
  payload={f'{p}/{i}':t for p,i,s,t in rows if s!=t and 'preflight' not in path.name}
  extra=set()
  if 'R37-' in path.name:
   extra={'foxhash'}
   h=sha256(z.read('foxhash')).hexdigest()
   assert h=='1d4b895fdc12235ea0b345f15aaebc168c10d7ffaf4cc3385aba6dac48ea0200' and h in script
   assert 'Requires OrangeFox R2' in script and 'wait "$job"' in script
  assert set(z.namelist())==set(payload)|extra|{'META-INF/com/google/android/update-binary','META-INF/com/google/android/updater-script'}
  for f,h in payload.items():
   data=z.read(f)
   assert len(data)==16777216 and sha256(data).hexdigest()==h
  return [(p,i,s) for p,i,s,t in rows],[(p,i,t) for p,i,s,t in rows]
prev=P('../YT5760B-R36')
a,b=check(next(P('.').glob('*install*.zip')))
assert (a,b)==check(next(P('.').glob('*preflight*.zip')))
assert a==check(next(prev.glob('*install*.zip')))[1]
c,d=check(next(P('.').glob('*to-R25m-rollback*.zip')))
assert b==c and d==check(next(prev.glob('*to-R25m-rollback*.zip')))[1]
print('All 242 ranges match R36 input, R37 target and R25m rollback. CRC and payload hashes passed.')
