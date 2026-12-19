set -euo pipefail
ln -s ../r31/R31.system.img R31.system.img
ln -s ../r32b-rev4/R32.system.img R32.system.img
cp ../r32b-rev4/meta.json .
d=../review5
: "${POLICY_BIN:?Set the host SELinux tool directory}"
bash "$d/verify.sh" >checks.log
(cd "$d"; python3 compare.py) >diff.log
cp "$d/regression.log" .
test "$(grep -c expected checks.log)" = 137
test "$(grep -c expected regression.log)" = 220
test ! -s "$d/permissive"
cp "$d/led.cil" .
cat ../r32b-rev4/candidate.cil <(echo) led.cil >candidate.cil
cat "$d/base.cil" <(echo) led.cil | cmp - "$d/vendor-test.cil"
echo '4dd3d12a102cad72768054dde43df585ecefc69b5e38fb3c4d7369dd826bbc3c  ../review5/led.bin'|sha256sum -c -
cp --sparse=always ../r32b-rev4/R32.vendor.img R32.vendor.img
sha256sum -c ../r32b-rev4/R32.sha256
mkdir orig ven
trap 'for m in ven orig;do if mountpoint -q "$m";then umount "$m";fi;done' EXIT
mount -o loop,ro,noload,nodev,nosuid,noexec ../r32b-rev4/R32.vendor.img orig
mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec R32.vendor.img ven
python3 verify.py vendor patch
umount ven
e2fsck -fn R32.vendor.img >fsck.vendor.log
e2fsck -fn R32.system.img >fsck.system.log
mount -o loop,ro,noload,nodev,nosuid,noexec R32.vendor.img ven
python3 verify.py vendor check
umount ven orig
sha256sum R32.system.img R32.vendor.img |tee R32.sha256
cmp <(head -1 R32.sha256) <(head -1 ../r32b-rev4/R32.sha256)
