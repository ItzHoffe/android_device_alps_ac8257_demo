set -euo pipefail
ln -s ../r31/R31.system.img R31.system.img
cp ../r32b/meta.json .
d=../r32-review2
: "${POLICY_BIN:?Set the host SELinux tool directory}"
bash "$d/check.sh" >thermal.log
cp "$d/regression.log" .
test "$(grep -c expected thermal.log)" = 27
test "$(grep -c expected regression.log)" = 220
test ! -s "$d/permissive"
cp "$d/thermal-read.cil" .
cat ../r32b/candidate.cil <(echo) thermal-read.cil >candidate.cil
cat ../r32b/vendor_sepolicy.cil <(echo) thermal-read.cil | cmp - "$d/vendor-test.cil"
echo '06f3fda4221be5c60e67a4a5412d066040d1da7901e3f0f803ee9d9cee906abc  ../r32-review2/thermal.bin
628a34df56dd7476918ae7da0549a68e15cc6fdfab931d4f824d82d895256050  ../r32-review2/pinned/yt5760b_acc' | sha256sum -c -
mkdir orig ven
trap 'for m in ven orig;do if mountpoint -q "$m";then umount "$m";fi;done' EXIT
for part in system vendor;do
 f=R32.$part.img
 cp --sparse=always ../r32b/$f "$f"
 grep " $f$" ../r32b/R32.sha256 | sha256sum -c -
 mount -o loop,ro,noload,nodev,nosuid,noexec ../r32b/$f orig
 mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec "$f" ven
 python3 verify.py "$part" patch
 umount ven
 e2fsck -fn "$f" >"fsck.$part.log"
 mount -o loop,ro,noload,nodev,nosuid,noexec "$f" ven
 python3 verify.py "$part" check
 umount ven orig
done
sha256sum R32.system.img R32.vendor.img |tee R32.sha256
