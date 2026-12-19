set -euo pipefail
cd "$R"
awk '/expected/ && $1 != substr($NF,1,length($NF)-1){print;exit 1}' checks.log
mkdir -p system vendor
test -f R30.system.img && test ! -e R31.system.img
echo '205d046ab936abb0a1ffb0f625007ec8d4aaf02ede9561d1a210f505188057f4  R30.system.img' | sha256sum -c -
mkdir -p gpsclasses
javac --release 8 -d gpsclasses AccGps.java GpsCheck.java
java -ea -cp gpsclasses GpsCheck
java -cp ../tree/prebuilts/sdk/tools/lib/d8.jar com.android.tools.r8.D8 --min-sdk-version 29 --output gps.zip gpsclasses/AccGps*.class
cp gps.zip gps.jar
cp --sparse=always R30.system.img R31.system.img
mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec R31.system.img system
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
def service(old):
 flags=b' -Xint -Xusejit:false'
 assert old.count(flags)==1 and b'u:r:yt26_media:s0' in old
 return old.replace(flags,b'')
with zipfile.ZipFile('gps.jar') as z:
 assert z.testzip() is None and z.namelist()==['classes.dex']
 dex=z.read('classes.dex')
 assert all(t in dex for t in (b'org.librehu.headunit(',b'org.librehu.launcher(',b'org.librehu.service(',b'IGnss',b'location_mode'))
replace('etc/init/yt5760b-media.rc','9ed31743033659fef0bdd3dc1079381d7559309863f2d6920e9a2cb386eaacc5',service)
replace('framework/yt5760b-accgps.jar','003b94e1c2697f447cf6490facb39cb93a19c60d3ffe96802aca9610513b2f6b',lambda _:P('gps.jar').read_bytes())
PY
umount system
e2fsck -fn R31.system.img >fsck.system.log
cp --sparse=always ../r30/R30.vendor.img R31.vendor.img
mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec R31.vendor.img vendor
python3 - <<'PY'
from pathlib import Path as P
import os
for name,old,new in [('vendor_sepolicy.cil','vendor_sepolicy.cil','vendor_sepolicy.cil'),('precompiled_sepolicy','final.bin','r31.bin')]:
 p=P('vendor/etc/selinux')/name
 assert not p.is_symlink() and p.stat().st_nlink==1 and p.read_bytes()==(P('../r30')/old).read_bytes()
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
e2fsck -fn R31.vendor.img >fsck.vendor.log
set -euo pipefail
ulimit -c 0
cd "$R"; b=../tree/out/host/linux-x86/bin; for p in system vendor; do mount -t ext4 -o ro,loop,noload,nosuid,nodev,noexec R31.$p.img $p; done; s=system/system/etc/selinux; v=vendor/etc/selinux;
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
cmp final.bin r31.bin
grep -F 'bpf.progs_loaded' $s/plat_property_contexts
grep -n 'emdlogger1' vendor/etc/init/*.rc | head -4 || true
grep -F 'persist.sys.theme' $s/plat_property_contexts
grep -E '^netd ' $s/plat_service_contexts
cmp gps.jar system/system/framework/yt5760b-accgps.jar
grep -F 'app_process64 /system/bin --nice-name=yt5760b_media R22Audio' system/system/etc/init/yt5760b-media.rc
echo validated
