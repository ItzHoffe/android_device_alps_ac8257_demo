set -euo pipefail
ln -s ../r31/R31.system.img R31.system.img
ln -s ../r32b-rev2/R32.system.img R32.system.img
cp ../r32b-rev2/meta.json .
d=../review3
: "${POLICY_BIN:?Set the host SELinux tool directory}"
bash "$d/verify.sh" >checks.log
cp "$d/regression.log" .
test "$(grep -c expected checks.log)" = 101
test "$(grep -c expected regression.log)" = 220
test ! -s "$d/permissive"
cp "$d/audio-read.cil" .
cat ../r32b-rev2/candidate.cil <(echo) audio-read.cil >candidate.cil
cat "$d/base.cil" <(echo) audio-read.cil | cmp - "$d/vendor-test.cil"
echo '53443a40a1fd746915297d843af20ea06e6c76fb3160c79e792ad60e1961f1ac  ../review3/audio.bin'|sha256sum -c -
cp --sparse=always ../r32b-rev2/R32.vendor.img R32.vendor.img
sha256sum -c ../r32b-rev2/R32.sha256
mkdir orig ven
trap 'for m in ven orig;do if mountpoint -q "$m";then umount "$m";fi;done' EXIT
mount -o loop,ro,noload,nodev,nosuid,noexec ../r32b-rev2/R32.vendor.img orig
mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec R32.vendor.img ven
python3 verify.py vendor patch
umount ven
e2fsck -fn R32.vendor.img >fsck.vendor.log
e2fsck -fn R32.system.img >fsck.system.log
mount -o loop,ro,noload,nodev,nosuid,noexec R32.vendor.img ven
python3 verify.py vendor check
umount ven orig
sha256sum R32.system.img R32.vendor.img |tee R32.sha256
cmp <(head -1 R32.sha256) <(head -1 ../r32b-rev2/R32.sha256)
