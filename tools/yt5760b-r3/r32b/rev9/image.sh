set -euo pipefail
base=../r32b-rev8
test ! -s ../review7/permissive
trap 'for m in original ven sys;do if mountpoint -q "$m";then umount "$m";fi;done' EXIT
ro(){ mount -o loop,ro,noload,nodev,nosuid,noexec "$1" "$2"; }

sha256sum -c "$base/R32.sha256"
ro "$base/R32.system.img" sys
ro "$base/R32.vendor.img" ven
python3 review.py | tee init.log
cmp ven/etc/selinux/vendor_sepolicy.cil ../review7/vendor-test.cil
cmp ven/etc/selinux/precompiled_sepolicy ../review7/sched.bin
umount sys ven
for pair in 'system sys' 'vendor ven';do
 set -- $pair
 mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec "R32.$1.img" "$2"
done
python3 verify.py patch
umount sys ven
for pair in 'system sys' 'vendor ven';do
 set -- $pair
 e2fsck -fn "R32.$1.img" >"fsck.$1.log"
 ro "$base/R32.$1.img" original
 ro "R32.$1.img" "$2"
 python3 verify.py "$2"
 umount original "$2"
done
sha256sum R32.system.img R32.vendor.img |tee R32.sha256
