set -euo pipefail
ln -s ../r32usb/R32/host.img R32.system.img
ln -s ../r31/R31.system.img R31.system.img
cp ../r32/meta.json .
cp ../r32/audit/{candidate.cil,candidate.bin,vendor_sepolicy.cil,checks.log} .
echo 'c0c415eb4d12ad31af024e3d0695851069988b058efe078fb24133a6efefd517  candidate.bin'|sha256sum -c -
(cat ../r32/vendor_sepolicy.cil; echo; cat candidate.cil) | cmp - vendor_sepolicy.cil
test "$(grep -c expected checks.log)" = 220
awk '/expected/ && $1 != substr($NF,1,length($NF)-1){print;exit 1}' checks.log
"${SEPOLICY_ANALYZE:-sepolicy-analyze}" candidate.bin permissive >permissive
test ! -s permissive
cp --sparse=always ../r32/R32.vendor.img R32.vendor.img
echo 'b392496a427caff6ba7475149363cb5dca16390b8bc25dc147a8805dc316b373  R32.vendor.img'|sha256sum -c -
mkdir ven orig
trap 'for m in ven orig;do if mountpoint -q "$m";then umount "$m";fi;done' EXIT
mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec R32.vendor.img ven
python3 - <<'PY'
from pathlib import Path as P
import os
for name,old,new in [('vendor_sepolicy.cil','vendor_sepolicy.cil','vendor_sepolicy.cil'),('precompiled_sepolicy','r32.bin','candidate.bin')]:
 p=P('ven/etc/selinux')/name
 assert not p.is_symlink() and p.stat().st_nlink==1 and p.read_bytes()==(P('../r32')/old).read_bytes()
 assert os.getxattr(p,'security.selinux')
 p.write_bytes(P(new).read_bytes())
PY
umount ven
e2fsck -fn R32.vendor.img >fsck.vendor.log
e2fsck -fn R32.system.img >fsck.system.log
mount -o loop,ro,noload,nodev,nosuid,noexec R32.vendor.img ven
mount -o loop,ro,noload,nodev,nosuid,noexec ../r32/R32.vendor.img orig
python3 - <<'PY'
from pathlib import Path as P
import os,stat,hashlib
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
a,b=manifest(P('orig')),manifest(P('ven'))
assert a.keys()==b.keys()
assert all(a[k][0]==b[k][0] for k in a)
assert {k for k in a if a[k]!=b[k]}=={'etc/selinux/precompiled_sepolicy','etc/selinux/vendor_sepolicy.cil'}
assert P('ven/etc/selinux/precompiled_sepolicy').read_bytes()==P('candidate.bin').read_bytes()
assert P('ven/etc/selinux/vendor_sepolicy.cil').read_bytes()==P('vendor_sepolicy.cil').read_bytes()
print(len(a),'vendor paths checked')
PY
umount ven orig
sha256sum R32.system.img R32.vendor.img >R32.sha256
cmp <(head -1 R32.sha256 | cut -d' ' -f1) <(awk '$2=="host.img"{print $1}' ../r32usb/R32/images.sha256)
cat R32.sha256
