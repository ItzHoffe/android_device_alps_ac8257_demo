set -euo pipefail
cd "$R"
awk '/expected/ && $1 != substr($NF,1,length($NF)-1){print;exit 1}' checks.log
mkdir -p system vendor
ln -s R29.system.img R30.system.img
cp --sparse=always ../r29/R29.vendor.img R30.vendor.img
mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec R30.vendor.img vendor
python3 - <<'PY'
from pathlib import Path as P
import os
for name,old,new in [('vendor_sepolicy.cil','vendor_sepolicy.cil','vendor_sepolicy.cil'),('precompiled_sepolicy','final.bin','r30.bin')]:
 p=P('vendor/etc/selinux')/name
 assert not p.is_symlink() and p.stat().st_nlink==1 and p.read_bytes()==(P('../r29')/old).read_bytes()
 def meta():
  s=p.stat()
  return s.st_uid,s.st_gid,s.st_mode,{x:os.getxattr(p,x) for x in os.listxattr(p)}
 m=meta()
 assert 'security.selinux' in m[-1]
 print(name,m)
 p.write_bytes(P(new).read_bytes())
 assert m==meta()
PY
umount vendor
e2fsck -fn R30.vendor.img >fsck.vendor.log
set -euo pipefail
ulimit -c 0
cd "$R"; b=../tree/out/host/linux-x86/bin; for p in system vendor; do mount -t ext4 -o ro,loop,noload,nosuid,nodev,noexec R30.$p.img $p; done; s=system/system/etc/selinux; v=vendor/etc/selinux;
v=vendor/etc/selinux
$b/secilc -m -M true -G -c 31 -o final.bin -f /dev/null $s/plat_sepolicy.cil $s/mapping/28.0.cil $v/plat_pub_versioned.cil $v/vendor_sepolicy.cil
cmp final.bin $v/precompiled_sepolicy
cmp $s/plat_sepolicy_and_mapping.sha256 $v/precompiled_sepolicy.plat_and_mapping.sha256
$b/sepolicy-analyze final.bin permissive >final.permissive
test ! -s final.permissive
cmp system/system/bin/init ../r26/enforcing/init
sha256sum system/odm/yt5760b-gpu/lib/modules/*ko > radio.txt
$b/checkfc final.bin $v/vendor_file_contexts
$b/checkfc final.bin $s/plat_file_contexts
$b/checkfc -p final.bin $v/vendor_property_contexts
awk '$3=="exact"' $s/plat_property_contexts >exact
awk '$3!="exact"' $s/plat_property_contexts >prefix
$b/checkfc -p final.bin exact
$b/checkfc -p final.bin prefix
if test -x $b/property_info_checker; then $b/property_info_checker final.bin $s/plat_property_contexts $v/vendor_property_contexts; echo property_info_checker_OK; fi
$b/checkfc -s final.bin $s/plat_service_contexts
$b/checkfc -l final.bin $s/plat_hwservice_contexts
$b/checkfc -l final.bin $v/vendor_hwservice_contexts
$b/checkfc -v final.bin $v/vndservice_contexts
$b/host_init_verifier vendor/etc/init/mtk_agpsd.rc

for i in system/system/etc/init/yt5760b*.rc; do echo "$i"; $b/host_init_verifier "$i"; done
grep -E '^(thermalservice|inputflinger) ' $s/plat_service_contexts
cmp final.bin r30.bin
grep -F 'bpf.progs_loaded' $s/plat_property_contexts
grep -n 'emdlogger1' vendor/etc/init/*.rc | head -4 || true
grep -F 'persist.sys.theme' $s/plat_property_contexts
grep -E '^netd ' $s/plat_service_contexts
echo validated
