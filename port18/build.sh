#!/bin/bash
# Run in the dedicated 18.1 source root. Never installs an image.
set -eo pipefail
device=device/xyauto/yt5760b
test "$(git -C "$device" branch --show-current)" = xyauto/lineage-18.1
test "$(git -C .repo/manifests rev-parse HEAD)" = 59af7b66b1b48921fe7d2ee357a368f405c6c99f
bash "$device/port18/prepare.sh"
source build/envsetup.sh
lunch lineage_yt5760b-userdebug
test "$(get_build_var PLATFORM_SDK_VERSION)" = 30
test "$(get_build_var TARGET_NO_KERNEL)" = true
test "$(get_build_var BOARD_SYSTEMIMAGE_PARTITION_SIZE)" = 3221225472
m -j6 systemimage checkvintf secilc sepolicy-analyze signapk
host=$(get_build_var HOST_OUT_EXECUTABLES)
target=$(get_build_var PRODUCT_OUT)
test -s "$target/system.img"
if [[ -n ${YT44_VENDOR:-} ]];then
    work=$(mktemp -d)
    mkdir -p "$work/root"
    ln -s "$(realpath "$target/system")" "$work/root/system"
    PATH="$PWD/$host:$PATH" bash "$device/port18/check-policy.sh" "$work/root" "$YT44_VENDOR" "$work/combined"
fi
