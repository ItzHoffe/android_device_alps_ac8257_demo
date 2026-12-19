set -euo pipefail
cd "$R"
awk '/expected/ && $1 != substr($NF,1,length($NF)-1){print;exit 1}' checks.log
mkdir -p system vendor
test -f R31.system.img && test ! -e R32.system.img
echo '95f94581f0e496d522989c1025b2b10618a329a9cd34d98fd6c8c290eeda61cc  R31.system.img' | sha256sum -c -
mkdir -p gpsclasses
javac --release 8 -d gpsclasses AccGps.java GpsCheck.java
java -ea -cp gpsclasses GpsCheck
java -cp ../tree/prebuilts/sdk/tools/lib/d8.jar com.android.tools.r8.D8 --min-sdk-version 29 --output gps.zip gpsclasses/AccGps*.class
cp gps.zip gps.jar
cp --sparse=always R31.system.img R32.system.img
mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec R32.system.img system
python3 - <<'PY'
from pathlib import Path as P
from hashlib import sha256
import os,zipfile
def replace(path,expected,fn):
 p=P('system/system')/path
 assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1
 def metadata():
  s=p.stat()
  return s.st_uid,s.st_gid,s.st_mode,{x:os.getxattr(p,x) for x in os.listxattr(p)}
 before=metadata()
 assert 'security.selinux' in before[-1]
 old=p.read_bytes()
 assert sha256(old).hexdigest()==expected
 new=fn(old)
 assert new!=old
 p.write_bytes(new)
 assert metadata()==before and p.read_bytes()==new
 print(path,sha256(new).hexdigest())
with zipfile.ZipFile('gps.jar') as z:
 assert z.testzip() is None and z.namelist()==['classes.dex']
 dex=z.read('classes.dex')
 assert all(t in dex for t in (b'org.librehu.headunit(',b'org.librehu.launcher(',b'org.librehu.service(',b'IGnss',b'location_mode'))
replace('framework/yt5760b-accgps.jar','e26515f47170ccf84daab078ad8c57c0e398ffcdefb5ca65e68f9586bca1bbaf',lambda _:P('gps.jar').read_bytes())
PY
umount system
e2fsck -fn R32.system.img >fsck.system.log
cp --sparse=always ../r31/R31.vendor.img R32.vendor.img
mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec R32.vendor.img vendor
python3 - <<'PY'
from pathlib import Path as P
import os
for name,old,new in [('vendor_sepolicy.cil','vendor_sepolicy.cil','vendor_sepolicy.cil'),('precompiled_sepolicy','final.bin','r32.bin')]:
 p=P('vendor/etc/selinux')/name
 assert not p.is_symlink() and p.stat().st_nlink==1 and p.read_bytes()==(P('../r31')/old).read_bytes()
 def meta():
  s=p.stat()
  return s.st_uid,s.st_gid,s.st_mode,{x:os.getxattr(p,x) for x in os.listxattr(p)}
 m=meta()
 assert 'security.selinux' in m[-1]
 print(name,m)
 p.write_bytes(P(new).read_bytes())
 assert m==meta()
import hashlib
p=P('vendor/etc/seccomp_policy/mediacodec.policy')
assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1
old=p.read_bytes()
assert hashlib.sha256(old).hexdigest()=='d33cf78f0919740f748b2cefcb39f26b9fc96b23239150cb2ced7eb6dd8ac4a6'
assert b'clock_nanosleep' not in old
m=meta()
assert 'security.selinux' in m[-1]
new=old+(b'' if old.endswith(b'\n') else b'\n')+b'clock_nanosleep: 1\n'
p.write_bytes(new)
assert meta()==m and p.read_bytes()==new
PY
umount vendor
e2fsck -fn R32.vendor.img >fsck.vendor.log
set -euo pipefail
ulimit -c 0
cd "$R"; b=../tree/out/host/linux-x86/bin; for p in system vendor; do mount -t ext4 -o ro,loop,noload,nosuid,nodev,noexec R32.$p.img $p; done; s=system/system/etc/selinux; v=vendor/etc/selinux;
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
cmp final.bin r32.bin
grep -F 'bpf.progs_loaded' $s/plat_property_contexts
grep -n 'emdlogger1' vendor/etc/init/*.rc | head -4 || true
grep -F 'persist.sys.theme' $s/plat_property_contexts
grep -E '^netd ' $s/plat_service_contexts
cmp gps.jar system/system/framework/yt5760b-accgps.jar
grep -F 'app_process64 /system/bin --nice-name=yt5760b_media R22Audio' system/system/etc/init/yt5760b-media.rc
test "$(grep -hc '^clock_nanosleep: 1' vendor/etc/seccomp_policy/mediacodec.policy)" = 1
! grep -q '^clock_nanosleep:' system/system/etc/seccomp_policy/mediacodec.policy
grep -q 'define __NR_clock_nanosleep (__NR_SYSCALL_BASE + 265)' ../tree/bionic/libc/kernel/uapi/asm-arm/asm/unistd-common.h
cmp radio.txt ../r31/radio.txt
echo validated
