#
# Copyright (C) 2026 The LineageOS Project
# Copyright (C) 2026 LibreHU
#
# SPDX-License-Identifier: Apache-2.0
#

PRODUCT_SHIPPING_API_LEVEL := 28

# Android 10 loads product/build.prop after the stock vendor's zygote32 default.
PRODUCT_PRODUCT_PROPERTIES += ro.zygote=zygote64_32

# Vendor stock d'Android 9 sous un system Android 10 : ses bibliotheques sont liees aux bibliotheques VNDK de la
# version 28, que le system garde a cote des siennes (/system/lib*/vndk-28, vndk-sp-28 ; prebuilts/vndk/v28, choisies
# par le linker d'apres ro.vndk.version=28 du vendor). Sans elles, les HAL du vendor ne se chargent pas.
PRODUCT_EXTRA_VNDK_VERSIONS := 28

# Ecran 1280 x 720 (wm size du stock), 160 dpi
# Animation de demarrage de LineageOS a la taille de l'ecran (sans ces valeurs : 1080 x 1920, portrait,
# vendor/lineage/bootanimation/Android.mk).
TARGET_SCREEN_WIDTH := 1280
TARGET_SCREEN_HEIGHT := 720
PRODUCT_AAPT_CONFIG := normal
PRODUCT_AAPT_PREF_CONFIG := mdpi
PRODUCT_CHARACTERISTICS := tablet

PRODUCT_SYSTEM_DEFAULT_PROPERTIES += ro.sf.lcd_density=160

# Android 11 upgrade on the fixed R44 partition map.
PRODUCT_USE_DYNAMIC_PARTITIONS := false
PRODUCT_SYSTEM_PROPERTIES += ro.hardware.vulkan=librehu ro.config.media_vol_steps=63 ro.config.media_vol_default=5
YT18_PAYLOAD := device/xyauto/yt5760b/port18/payload
ifeq ($(wildcard $(YT18_PAYLOAD)/system/bin/yt5760b_acc),)
$(error Run port18/stage.py with the verified R44 system mount)
endif
PRODUCT_COPY_FILES += $(call find-copy-subdir-files,*,$(YT18_PAYLOAD)/odm,root/odm)
# Verify all R44 inputs but replace the old adapter, rc and quiet jar at build time.
YT18_ACC := device/xyauto/yt5760b/tools/yt5760b-r3
YT18_REPLACED := system/bin/yt5760b_acc system/etc/init/yt5760b-acc.rc system/framework/yt5760b-quiet.jar
PRODUCT_COPY_FILES += $(filter-out $(addprefix %:,$(YT18_REPLACED)),$(call find-copy-subdir-files,*,$(YT18_PAYLOAD)/system,system))
PRODUCT_PACKAGES += yt5760b_acc yt5760b-quiet
PRODUCT_COPY_FILES += $(YT18_ACC)/r47/Vendor_2454_Product_6500_Version_0010.kl:system/usr/keylayout/Vendor_2454_Product_6500_Version_0010.kl
