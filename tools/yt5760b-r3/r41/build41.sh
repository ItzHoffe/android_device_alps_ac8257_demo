set -euo pipefail
export PATH="$PWD/source/out/host/linux-x86/bin:$PATH"
bash mount39.sh
trap 'for m in original ven sys source; do if mountpoint -q "$m";then umount "$m";fi;done' EXIT
cmp R40.sha256 ../r40sleep/R32.sha256
sha256sum -c R40.sha256
echo 'ead1019d48ed36c465240cde358eb34f673a67175755509695404214c87b1e95  librehu_wifi_wpa3_twrp.zip'|sha256sum -c -
unzip -o -q librehu_wifi_wpa3_twrp.zip 'wifi/*'
(cd wifi;sha256sum -c SHA256SUMS)
cp ../r40/upper/out/target/product/yt5760b/vendor/lib64/libkeystore-*wifi-hidl.so wifi/lib64/
sha256sum -c keystore.sha256
umount ven
mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec R32.vendor.img ven
python3 edit41.py patch
umount ven
e2fsck -fn R32.vendor.img >fsck.vendor.log
e2fsck -fn R32.system.img >fsck.system.log
mount -o loop,ro,noload ../r40sleep/R32.vendor.img original
bash mount39.sh
python3 edit41.py
bash validate.sh
sha256sum R32.*img |tee R32.sha256
sed s/R40/R41/g ../r40sleep/pack.py >pack.py
sed s/R40/R41/g ../r40sleep/test32.py >test32.py
sed -n '/^python3 -u pack.py/,$p' ../r40sleep/package.sh >package.sh
bash -eo pipefail package.sh
