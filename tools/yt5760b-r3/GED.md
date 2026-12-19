# R24 graphics SELinux investigation

Offline candidate for the R23B system with the R24 Wi-Fi module. Do not install this CIL or switch enforcement on the unit. The live policy is permissive and an unmodified strict build already fails.

During wireless projection, the retained kernel audit window contained 784 denied ioctl records. Of these, 281 came from mediacodec, 170 from hal_graphics_composer_default and two from surfaceflinger. These counts describe the retained window only. The candidate covers these observed service requests against proc_ged. Existing vendor file access stays unchanged. No rules for app domains or generic debugfs are added.

The decoder thread MtkOmxVdecDecod issued 0x6765 and 0x6766, corresponding to GE_GET and GE_SET in the MediaTek GED headers. Review the driver dispatch and buffer validation before relying on ioctl numbers for isolation. The app RenderThread also used the sw_sync node under debugfs. Investigate a dedicated labeled sync interface instead of extending access to the whole debug filesystem.

Strict compilation produced byte-identical diagnostics for both inputs. There were 179 neverallow failures, 133 in plat_sepolicy.cil and 46 in plat_pub_versioned.cil. A diagnostic compile without neverallow validation confirmed syntax only. Neither binary was installed.

## Reproduce the strict comparison

Use the four policy files from the same installation, including the 28.0 mapping. Place them in the current directory alongside ged-ioctl.cil. Compare diagnostics before changing the device build.

    secilc -m -M true -G -c 31 plat_sepolicy.cil 28.0.cil plat_pub_versioned.cil vendor_sepolicy.cil -o baseline.bin -f /dev/null
    secilc -m -M true -G -c 31 plat_sepolicy.cil 28.0.cil plat_pub_versioned.cil vendor_sepolicy.cil ged-ioctl.cil -o candidate.bin -f /dev/null

Next, inspect how the Android 9 vendor public policy was versioned against the Android 10 platform. Keep neverallow checks intact. A successful strict compilation and separate hardware tests are required before enabling enforcement.
