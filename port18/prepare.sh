#!/bin/bash
set -eo pipefail
device=device/xyauto/yt5760b
test -f build/envsetup.sh
test -f "$device/port18/payload/odm/yt-project.rc"
(cd "$device/port18/payload" && sha256sum --quiet -c ../payload.sha256)
apply_one() {
    if git -C "$1" apply --reverse --check "$PWD/$2" 2>/dev/null;then return 0;fi
    git -C "$1" apply --check "$PWD/$2"
    git -C "$1" apply "$PWD/$2"
}
apply_one system/core "$device/port18/init.patch"
apply_one frameworks/base "$device/port18/framework.patch"
apply_one packages/apps/Bluetooth "$device/port18/a2dp.patch"
apply_one packages/apps/Bluetooth "$device/port18/radio-bt.patch"
apply_one frameworks/opt/net/wifi "$device/port18/radio-wifi.patch"
apply_one frameworks/native "$device"/tools/yt5760b-patches/frameworks_native/*.patch
test "$(grep -c '^import /odm/yt5760b-init.ac8257.rc$' system/core/rootdir/init.rc)" = 1
! grep -Fq 'import /vendor/etc/init/hw/init.${ro.hardware}.rc' system/core/rootdir/init.rc || exit 1
