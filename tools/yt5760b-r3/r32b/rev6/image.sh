set -euo pipefail
: "${POLICY_BIN:?Set host tools directory}"
base=../r32b-rev5
ln -s ../r31/R31.system.img R31.system.img
cp "$base/meta.json" "$base/candidate.cil" .
mkdir -p sys ven original
trap 'for m in original ven sys;do if mountpoint -q "$m";then umount "$m";fi;done' EXIT
ro(){ mount -o loop,ro,noload,nodev,nosuid,noexec "$1" "$2"; }
for part in system vendor;do
 cp --sparse=always "$base/R32.$part.img" .
done
sha256sum -c "$base/R32.sha256"
ro "$base/R32.system.img" sys
ro "$base/R32.vendor.img" ven
python3 net-init-review/review.py | tee ownership.log
mkdir -p edit/sys/odm edit/ven/etc/init/hw
for f in sys/odm/yt5760b-init.ac8257.rc ven/etc/init/hw/init.connectivity.rc; do
 cp "$f" "edit/$f"
done
patch -d edit -p1 --fuzz=0 --batch --no-backup-if-mismatch <ownership.patch
umount sys ven
for pair in 'system sys' 'vendor ven';do
 set -- $pair
 mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec "R32.$1.img" "$2"
done
python3 - <<'PY'
from pathlib import Path
import os
for path in ('sys/odm/yt5760b-init.ac8257.rc','ven/etc/init/hw/init.connectivity.rc'):
 p=Path(path)
 assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1
 assert os.getxattr(p,'security.selinux')
 p.write_bytes((Path('edit')/p).read_bytes())
PY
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
bash ../review5/verify.sh >checks.log
cp ../review5/regression.log .
test "$(grep -c expected checks.log)" = 137
test "$(grep -c expected regression.log)" = 220
test ! -s ../review5/permissive
echo '4dd3d12a102cad72768054dde43df585ecefc69b5e38fb3c4d7369dd826bbc3c  ../review5/led.bin'|sha256sum -c -
