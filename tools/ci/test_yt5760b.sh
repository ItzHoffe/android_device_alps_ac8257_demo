#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Run with bash tools/ci/test_yt5760b.sh from a standalone device checkout.
set -euo pipefail

root=$(cd "$(dirname "$0")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir -p device/alps
ln -s "$root" device/alps/ac8257_demo
board=$(find -L device -maxdepth 4 -path '*/yt5760b/BoardConfig.mk')
test "$board" = device/alps/ac8257_demo/yt5760b/BoardConfig.mk

add_lunch_combo() { echo "$1"; }
source "$root/vendorsetup.sh" > combos
for product in lineage_ac8257_demo lineage_yt5760b; do
    grep -Fxq "$product-userdebug" combos
done

# Stub external Android dependencies, but evaluate our actual product include.
make -rR -f - <<'MAKE'
LOCAL_DIR := device/alps/ac8257_demo
TARGET_COPY_OUT_SYSTEM := system
include $(LOCAL_DIR)/AndroidProducts.mk
products := $(LOCAL_DIR)/lineage_ac8257_demo.mk $(LOCAL_DIR)/yt5760b/lineage_yt5760b.mk
inherit-product = $(if $(filter device/%,$(strip $(1))),$(eval include $(strip $(1))))
include $(word 2,$(products))
include $(LOCAL_DIR)/$(PRODUCT_DEVICE)/BoardConfig.mk
host := frameworks/native/data/etc/android.hardware.usb.host.xml:system/etc/permissions/android.hardware.usb.host.xml

check:
	@test "$(filter $(products),$(PRODUCT_MAKEFILES))" = "$(products)"
	@test "$(words $(wildcard $(products)))" = 2
	@test "$(filter lineage_ac8257_demo-userdebug lineage_yt5760b-userdebug,$(COMMON_LUNCH_CHOICES))" = "lineage_ac8257_demo-userdebug lineage_yt5760b-userdebug"
	@test "$(PRODUCT_NAME) $(PRODUCT_DEVICE)" = "lineage_yt5760b yt5760b"
	@test "$(TARGET_ARCH) $(TARGET_2ND_ARCH) $(PRODUCT_EXTRA_VNDK_VERSIONS)" = "arm64 arm 28"
	@test "$(BOARD_SYSTEMIMAGE_PARTITION_SIZE) $(BOARD_VENDORIMAGE_PARTITION_SIZE)" = "3221225472 838860800"
	@test "$(BOARD_BOOTIMAGE_PARTITION_SIZE) $(BOARD_RECOVERYIMAGE_PARTITION_SIZE) $(BOARD_CACHEIMAGE_PARTITION_SIZE)" = "10485760 33554432 117440512"
	@test -f "$(BOARD_VENDOR_SEPOLICY_DIRS)/file_contexts"
	@test "$(filter %/android.hardware.usb.host.xml,$(PRODUCT_COPY_FILES))" = "$(host)"
MAKE
echo "YT5760B product checks passed"
