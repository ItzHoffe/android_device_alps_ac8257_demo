#!/system/bin/sh
set -eu
# Preserve the stock XYAuto compatibility properties only outside LineageOS.
[ -z "$(getprop ro.lineage.version)" ] || exit 0
reset=/data/adb/ksu/bin/resetprop
"$reset" -n ro.build.version.release 9
"$reset" -n ro.build.version.sdk 28
