set -euo pipefail
ulimit -c 0
cd "$R"; b=../tree/out/host/linux-x86/bin; for p in system vendor; do mount -t ext4 -o ro,loop,noload,nosuid,nodev,noexec R26.$p.img $p; done; s=system/system/etc/selinux; v=vendor/etc/selinux;
v=vendor/etc/selinux
$b/secilc -m -M true -G -c 31 -o final.bin -f /dev/null $s/plat_sepolicy.cil $s/mapping/28.0.cil $v/plat_pub_versioned.cil $v/vendor_sepolicy.cil
cmp final.bin $v/precompiled_sepolicy
cmp $s/plat_sepolicy_and_mapping.sha256 $v/precompiled_sepolicy.plat_and_mapping.sha256
$b/sepolicy-analyze final.bin permissive >final.permissive
test ! -s final.permissive
cmp system/system/bin/init enforcing/init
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

echo validated
