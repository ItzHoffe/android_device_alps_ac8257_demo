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
  if 'R42-' in path.name:
   boot='417eb8323d2e47770aace9b173721dffd0027aaac5d39603513fd3353108f9c9' if 'rollback' in path.name else '2427f9af90100ae0a8af4334c7970486535e23db348c32d9aca75f9d4fbcffe1'
   assert script.count(boot)==(1 if 'preflight' in path.name else 2)
   assert 'a50e2a489c6802444cfdf031ca9fce0ba58768f1db11fc926e69549abfc604bf' in script
   writes=[l for l in script.splitlines() if 'of=' in l]
   assert len(writes)==int('preflight' not in path.name)
   assert all('of="$dev"' in l for l in writes)
  rows=[l.split() for l in script.split("<<'LIST'\n")[1].split('\nLIST')[0].splitlines()]
  assert len(rows)==242
  payload={f'{p}/{i}':t for p,i,s,t in rows if s!=t and 'preflight' not in path.name}
  extra=set()
  if 'R41-HAL2-' in path.name or 'R42-' in path.name:
   extra={'foxhash'}
   h=sha256(z.read('foxhash')).hexdigest()
   assert h=='1d4b895fdc12235ea0b345f15aaebc168c10d7ffaf4cc3385aba6dac48ea0200' and h in script
   assert 'Requires OrangeFox R2' in script and 'wait "$job"' in script
  assert set(z.namelist())==set(payload)|extra|{'META-INF/com/google/android/update-binary','META-INF/com/google/android/updater-script'}
  if 'R42-enforcing-install' in path.name:
   assert payload and all(k.startswith('vendor/') for k in payload)
   assert 'Vendor only' in script
  for f,h in payload.items():
   data=z.read(f)
   assert len(data)==16777216 and sha256(data).hexdigest()==h
  return [(p,i,s) for p,i,s,t in rows],[(p,i,t) for p,i,s,t in rows]
prev=P('../YT5760B-R41-HAL2')
a,b=check(next(P('.').glob('*install*.zip')))
assert (a,b)==check(next(P('.').glob('*preflight*.zip')))
assert a==check(next(prev.glob('*install*.zip')))[1]
c,d=check(next(P('.').glob('*to-R25m-rollback*.zip')))
assert b==c and d==check(next(prev.glob('*to-R25m-rollback*.zip')))[1]
print('All 242 ranges match R41-HAL2 input, R42 target and R25m rollback. CRC and payload hashes passed.')

bootzip=next(P('.').glob('*boot-to-R21*zip'))
assert sha256(bootzip.read_bytes()).hexdigest()=='bf223074459c4fa2d7944170ff756b342df891dc237e4433da3c01e2f694d11c'
with ZipFile(bootzip) as z:
 assert not z.testzip()
 assert sha256(z.read('boot.img')).hexdigest()=='417eb8323d2e47770aace9b173721dffd0027aaac5d39603513fd3353108f9c9'
 print('R37 to R21 rollback verified')
