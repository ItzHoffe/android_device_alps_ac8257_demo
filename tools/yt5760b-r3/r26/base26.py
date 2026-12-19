from pathlib import Path as P
import hashlib,gzip,struct,subprocess,re,shutil
def sha(f):
 with open(f,'rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
sys='../r2/R25m.system.img'
assert sha(sys)=='b79218553f12d56084e1253642793325e673b498d55e55e4e876b9f5100590e0'
assert sha('../R25.vendor.img')=='abf88905fead0e61c2c40d1a450da0521a2c31d5801661da0fc524d3d0180857'
raw=subprocess.check_output(['dumpe2fs',sys],text=True)
free=set()
for line in raw.splitlines():
 if not line.startswith('  Free blocks: '):continue
 for m in re.finditer(r'(\d+)(?:-(\d+))?',line):
  free.update(range(int(m[1]),int(m[2] or m[1])+1))
print('free',len(free),flush=True)
assert len(free)==361266
dst='R25m.system.img'
shutil.copyfile(sys,dst)
changes=set()
with open(dst,'r+b') as out:
 for idx,zero in enumerate(P('zeros').read_bytes()):
  if not zero:continue
  assert idx not in changes and idx<786432
  changes.add(idx)
  out.seek(idx*4096)
  block=bytes(4096)
  assert len(block)==4096
  out.write(block)
print('differences',len(changes),'allocated',len(changes-free),sorted(changes-free)[:15],flush=True)
assert not changes-free
assert sha(dst)=='593461b674d50b39051a978f4706142975a1eb27563a51ca9459bab21c9bda23'
print('R25m reconstructed')
