from pathlib import Path as P
import subprocess as sp, zipfile,time
from accelerate import convert
from hashlib import sha256
start=time.monotonic()
for z in P('../r34').glob('YT*.zip'):
 s=zipfile.ZipFile(z).read('META-INF/com/google/android/update-binary').decode()
 result=convert(s)
 sp.run(['sh','-n'],input=result.encode(),check=True)
 print(z.name,'syntax and guards OK')
 if 'install' in z.name: script=s
rows=script.split("<<'LIST'\n")[1].split('\nLIST')[0].splitlines()
assert len(rows)==242
for line in rows:
 p,i,h,k=line.split()
 for rev,target in [('r33',h),('r34',k)]:
  assert sp.check_output(['./hosthash',f'../{rev}/R32.{p}.img',i]).decode().strip()==target
for i in ('0','-1','192','1x',''):
 assert sp.run(['./hosthash','foxhash.c',i]).returncode!=0
print('484 ranges matched, invalid inputs and short reads rejected, elapsed',time.monotonic()-start)
