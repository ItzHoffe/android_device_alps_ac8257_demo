set -euo pipefail
bash mount39.sh
trap 'for m in original ven sys source; do if mountpoint -q "$m";then umount "$m";fi;done' EXIT
cmp R41.sha256 ../r41/R32.sha256
sha256sum -c R41.sha256
python3 hal.py dry
umount ven
mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec R32.vendor.img ven
python3 hal.py patch
umount ven
e2fsck -fn R32.vendor.img >fsck.vendor.log
e2fsck -fn R32.system.img >fsck.system.log
mount -o loop,ro,noload ../r41/R32.vendor.img original
bash mount39.sh
python3 hal.py
export PATH="$PWD/source/out/host/linux-x86/bin:$PATH"
host_init_verifier ven/etc/init/android.hardware.wifi@1.0-service-mediatek.rc
host_init_verifier ven/etc/init/hostapd.android.rc
bash validate.sh
sha256sum R32.*img |tee R32.sha256
sed s/R40/R41-HAL2/g ../r40sleep/pack.py >pack.py
sed s/R40/R41-HAL2/g ../r40sleep/test32.py >test32.py
sed -n '/^python3 -u pack.py/,$p' ../r40sleep/package.sh >package.sh
bash -eo pipefail package.sh
