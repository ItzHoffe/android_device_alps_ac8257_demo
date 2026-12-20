from pathlib import Path as P
import os,stat,hashlib,sys
expected={
  "sys/odm/yt5760b-init.ac8257.rc": "23fcf402f42d91a592b62de5e8e0a361c9694b8e3f4ccc952963b6506ca0e1f4",
  "sys/odm/yt-project.rc": "a18e435708d7adc334f6d18500136d28e0f529c250aebb6408557a8a19ee0ee4",
  "ven/etc/init/merged_hal_service.rc": "f14f83ce8990248c011def30a8f86470231cf57ffb3e03efe84e4b419e121789",
  "ven/etc/init/hw/init.ago.rc": "062983dfd5ab0382b52b1eb86d64b3692ee29e11a05d3ec0018c57cea3ff9570"
}
assert len(expected)==4
if sys.argv[1]=='patch':
 for f,digest in expected.items():
  p=P(f)
  assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1
  assert os.getxattr(p,'security.selinux')
  data=(P('candidate')/p).read_bytes()
  assert hashlib.sha256(data).hexdigest()==digest
  p.write_bytes(data)
 sys.exit(0)
target=P(sys.argv[1])
changes={}
for f,digest in expected.items():
 if P(f).parts[0]!=target.name:continue
 assert hashlib.sha256(P(f).read_bytes()).hexdigest()==digest
 changes[str(P(f).relative_to(target))]=digest
if target.name=='ven':
 ims=(target/'etc/init/init.volte_imsm_93.rc').read_text()
 assert ims.count('wait /only_for_timeout 1')==1
 assert 'on property:vendor.mtk.md1.status=ready\n    restart volte_imsm_93\n    wait /only_for_timeout 1\n' in ims
 print('Confirmed one-second delay after modem ready')
 ago='etc/init/hw/init.ago.rc'
 before=(P('original')/ago).read_text().splitlines()
 after=(target/ago).read_text().splitlines()
 assert after==[l for l in before if l.strip()!='write /proc/sys/vm/swappiness 150']
 assert 'write /sys/block/zram0/comp_algorithm lz4' in [l.strip() for l in after]
 assert 'swapon_all /vendor/etc/fstab.enableswap' in [l.strip() for l in after]
 assert 'zramsize=75%' in (target/'etc/fstab.enableswap').read_text()
 print('Verified lz4, swapon and 75% zram configuration')
def manifest(root):
 result={}
 for f in root.rglob('*'):
  s=f.lstat()
  meta=(s.st_mode,s.st_uid,s.st_gid,{k:os.getxattr(f,k,follow_symlinks=False) for k in os.listxattr(f,follow_symlinks=False)})
  h=None
  if stat.S_ISREG(s.st_mode):
   with f.open('rb') as stream:h=hashlib.file_digest(stream,'sha256').digest()
  elif stat.S_ISLNK(s.st_mode):h=os.readlink(f)
  result[str(f.relative_to(root))]=(meta,h)
 return result

a,b=manifest(P('original')),manifest(target)
assert a.keys()==b.keys()
assert all(a[k][0]==b[k][0] for k in a)
assert {k for k in a if a[k]!=b[k]}==set(changes)
print(len(a),'paths verified',changes)
