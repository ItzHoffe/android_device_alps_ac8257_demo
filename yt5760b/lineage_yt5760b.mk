#
# Copyright (C) 2026 The LineageOS Project
# Copyright (C) 2026 LibreHU
#
# SPDX-License-Identifier: Apache-2.0
#

# Inherit from those products. Most specific first.
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)

# Inherit some common LineageOS stuff (modem 4G present : profil telephone).
$(call inherit-product, vendor/lineage/config/common_full_phone.mk)

$(call inherit-product, device/alps/ac8257_demo/yt5760b/xyauto-device.mk)

PRODUCT_DEVICE := yt5760b
PRODUCT_NAME := lineage_yt5760b
PRODUCT_BRAND := XYAuto
PRODUCT_MODEL := YT5760B
PRODUCT_MANUFACTURER := XYAuto
