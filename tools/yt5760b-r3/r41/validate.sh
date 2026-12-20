set -euo pipefail
export PATH="$PWD/source/out/host/linux-x86/bin:$PATH"
mkdir -p rootfs
for p in system odm; do ln -sfT ../sys/$p rootfs/$p;done
ln -sfT ../sys/system/product rootfs/product
ln -sfT ../ven rootfs/vendor
checkvintf -c --rootdir="$PWD/rootfs" -D ro.product.first_api_level=28 >vintf.log 2>&1
tail -1 vintf.log
host_init_verifier ven/etc/init/hw/init.connectivity.rc
cmp ven/etc/selinux/precompiled_sepolicy ../r40sleep/policy.bin
sepolicy-analyze ven/etc/selinux/precompiled_sepolicy permissive >permissive
test ! -s permissive
python3 check41.py
