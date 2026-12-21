# XYAuto YT5760B on LineageOS 17.1

Place this repository at `device/alps/ac8257_demo`. From the Android tree root run

```sh
source build/envsetup.sh
lunch lineage_yt5760b-userdebug
m systemimage
```

This target builds the Android 10 system image for the 1280 ? 720 AC8257
board with a 3 GiB ext4 system partition. It retains 32-bit application
support and VNDK 28 for the Android 9 vendor libraries. The vendor build
contexts label the /avm directory in the system root.

The target assumes a compatible boot image and vendor partition. It does
not build the kernel, recovery or a flashable distribution. Verify the
partition map, vendor policy and graphics libraries for the specific board
before testing. Keep the existing ac8257_demo target for Jancar builds.
