set -eo pipefail
mountpoint -q source || mount -o ro,noload,loop /mnt/d/yt5760b-lineage-build/sources.ext4 source
mountpoint -q merged || mount -t overlay overlay -o lowerdir="$PWD/source",upperdir="$PWD/upper",workdir="$PWD/work" merged
patch -d merged -p1 --forward < ap0.patch
cd merged
export PATH="$PWD/prebuilts/build-tools/path/linux-x86:$PATH"
export ALLOW_MISSING_DEPENDENCIES=true
B=device/xyauto/yt5760b/BoardConfig.mk
grep -q '^WPA_SUPPLICANT_VERSION' "$B" || printf '\nWPA_SUPPLICANT_VERSION := VER_0_8_X\nBOARD_WPA_SUPPLICANT_DRIVER := NL80211\nBOARD_WPA_SUPPLICANT_PRIVATE_LIB := lib_driver_cmd_mt66xx\nBOARD_HOSTAPD_DRIVER :=\n' >> "$B"
sed -i "s/ifeq (\$(TARGET_DEVICE),ac8257_demo)/ifeq (\$(TARGET_DEVICE),yt5760b)/" device/xyauto/yt5760b/Android.mk
sed -i 's/^BOARD_HOSTAPD_DRIVER :=.*/BOARD_HOSTAPD_DRIVER := NL80211/' "$B"
grep -q '^BOARD_HOSTAPD_PRIVATE_LIB' "$B" || echo 'BOARD_HOSTAPD_PRIVATE_LIB := lib_driver_cmd_mt66xx' >>"$B"
sed -i '/^LOCAL_MODULE := android.hardware.wifi@1.0-service$/a LOCAL_MULTILIB := 32' hardware/interfaces/wifi/1.3/default/Android.mk
export OUT_DIR=out
source build/envsetup.sh
lunch lineage_yt5760b-userdebug
m -j6 android.hardware.wifi@1.0-service
