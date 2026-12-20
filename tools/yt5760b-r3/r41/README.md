# R41 Wi-Fi test for YT5760B

Use the R39 volume baseline with R37 boot and OrangeFox R2. The R41 installer carries the R40 sleep system unchanged plus R41 vendor changes. Do not install R40 first. Only the R41 packages listed in OrangeFox.sha256 belong to this set. The upstream TWRP ZIP supplies files to the build only.

## Changes and limits

The LibreHU wifi-wpa3-17.1 release, build 20261121 8027ca6, provides the ARM64 supplicant and HAL 1.2 library built against VNDK 28. The vendor partition only had 32-bit keystore helpers, so the build adds the two ARM64 Wi-Fi keystore client libraries from the R40 Android 10 build. No key material is included. The original executable label, socket, init arguments and interfaces 1.0 and 1.1 remain. The manifest declares 1.2 and drops the private MediaTek 2.0 supplicant service absent from the backport. The separate Wi-Fi chip HAL and hostapd remain unchanged.

The compiled backport includes SAE, OWE, DPP and P2P. The framework checks driver flags at runtime. The chip driver, scans, DK country code configuration and Android Auto code are unchanged from the R40 candidate. On-unit testing is required for Wi-Fi authentication, DPP provisioning, Wi-Fi Direct interoperability, receiver startup and ACC suspend. Possible regressions include clients relying on the private MediaTek extension.

LineageOS 17.1 has framework support through Wi-Fi chip HAL 1.3, supplicant 1.2 and hostapd 1.1. R41 uses 1.2, 1.2 and 1.0 respectively. Aware needs a NAN interface, disabled by default in the driver source. The driver feature list omits both RTT modes. Low latency needs SET_LATENCY_MODE from chip HAL 1.3 and an implementation behind it. This package enables none of those three features.

## Reproduction on Ryzen

Use a fresh r41 sibling of r40sleep and r39v. Copy the two R32.*img staging images from r40sleep with its R32.sha256 renamed R40.sha256, plus meta.json, faster.py, mount39.sh and manifest.inc. Create empty sys, ven, source and original mount points. Supply librehu_wifi_wpa3_twrp.zip from https://github.com/LibreHU/android_device_alps_ac8257_demo/releases/tag/wifi-wpa3-17.1 and the R40 Wi-Fi build output. Run bash build41.sh with SIGNING_KEY supplied privately. The packer and test harness use r39v as their input. The R40 system digest must remain unchanged. The build checks ELF imports and symbol versions, file labels and metadata, VINTF, init, filesystem consistency and enforcing policy. Run verify_local.py in the output directory on Windows.

## Future acceptance

Check the Android app assignment and run the read-only OrangeFox preflight with userdata unmounted. Stop on any mismatch. After installation verify SELinux, supplicant registration and Android capability bits for SAE, OWE and DPP. Test WPA2 fallback, WPA3-only, Enhanced Open and DPP with suitable peers. Test Pixel wireless projection with hardware decoding during normal scanning, then same-boot ACC wake after 180 seconds. No credentials in logs.

Full rollback from completed R41 requires the verified R37 to R21 boot rollback first, then the R41 to R25m system/vendor rollback in the same OrangeFox session without rebooting between them. R25m is permissive. Neither ZIP recovers arbitrary partial writes or restores Android settings.
