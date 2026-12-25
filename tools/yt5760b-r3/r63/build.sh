#!/usr/bin/env bash
# Build in a new private directory. Only the new vendor image is mounted writable.
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
if [ "$#" != 5 ]; then
    echo "Usage: $0 R60-system R60-vendor R62P-system R60-test.zip new-directory" >&2
    exit 2
fi
for input in "$1" "$2" "$3" "$4"; do test -f "$input"; done
old_system=$(realpath "$1")
old_vendor=$(realpath "$2")
system=$(realpath "$3")
template=$(realpath "$4")
mkdir -- "$5"
cd "$5"
unset PYTHONOPTIMIZE
mkdir sysref venref stage
cleanup() {
    for d in stage venref sysref; do
        if mountpoint -q "$d"; then umount "$d"; fi
    done
}
trap cleanup EXIT
check() { printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
check 287cc4e92748a5cbaa54c5580c234152131e5f4db3dddb3ef4340c23d87af65d "$old_system"
check ba4fabbea311dce4602c0ee5f771f7b733b3be5ffc93d21ac1c703912434a6e5 "$old_vendor"
check c06d6ed8a856f7a869f8d3c3aeeb241ff38b0203d66dfee16622aa91deadc979 "$system"
check 647cf4072a53d5377bbe02dd1635649b6e1b089fa256ed3432d8f35458d081f4 "$template"
check 2c2f13652570d6a6069515bc5fda7017defa0aadf29b99a499b1165d2936a65a "$here/r63.cil"
check b5603dc59138efb4ddc543405828be69c4cd4a61aca01978bbcc7a33efda73be "$here/check_certs.py"
mount_ro() { mount -t ext4 -o loop,ro,noload,nodev,nosuid,noexec "$1" "$2"; }
mount_ro "$system" sysref
mount_ro "$old_vendor" venref
s=sysref/system/etc/selinux
v=venref/etc/selinux
compile() {
    secilc -m -M true -G -c 31 -o "$1" -f /dev/null "$s/plat_sepolicy.cil" \
        "$s/mapping/28.0.cil" "$v/plat_pub_versioned.cil" "$2"
}
cmp "$s/plat_sepolicy_and_mapping.sha256" "$v/precompiled_sepolicy.plat_and_mapping.sha256"
compile base.bin "$v/vendor_sepolicy.cil"
cmp base.bin "$v/precompiled_sepolicy"
{ cat "$v/vendor_sepolicy.cil"; printf '\n'; cat "$here/r63.cil"; } >vendor.cil
compile policy.bin vendor.cil
check 4c5d6bc432ffde82e30b5f38f551fb17ce52e22c530d2f97d26a993d1dc663ff policy.bin
sepolicy-analyze policy.bin permissive >permissive.txt
test ! -s permissive.txt
for p in base policy; do checkpolicy -M -b -C -o "$p.dump" "$p.bin"; done
python3 -I "$here/diff63.py"
checkfc policy.bin "$v/vendor_file_contexts"
checkfc policy.bin "$s/plat_file_contexts"
checkfc -s policy.bin "$s/plat_service_contexts"

cp --sparse=always "$old_vendor" vendor.img
mount -t ext4 -o loop,rw,noexec,nodev,nosuid vendor.img stage
cat vendor.cil >stage/etc/selinux/vendor_sepolicy.cil
cat policy.bin >stage/etc/selinux/precompiled_sepolicy
umount stage
e2fsck -fn vendor.img
e2fsck -fn "$system"
mount_ro vendor.img stage
python3 -I "$here/compare.py"
umount venref
umount stage
mount_ro vendor.img venref
compile actual.bin "$v/vendor_sepolicy.cil"
cmp actual.bin "$v/precompiled_sepolicy"
cmp actual.bin policy.bin
python3 -I "$here/gate63.py"
umount venref
umount sysref
python3 -I "$here/fox.py" "$template" "$old_system" "$old_vendor" "$system" vendor.img
awk '{print $1,$3,$2}' fox/images.txt >fox/rollback-images.txt
