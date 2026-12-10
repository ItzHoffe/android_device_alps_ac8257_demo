# XYAuto YT5760B — experimental LineageOS 17.1 system image

Initial device configuration based on LibreHU commit `12a89d546934d230f84e77c3fe26dc4eea12834e`. Build and hardware validation are pending. The intended platform is the 1280×720 XYAuto YT5760B with the ARM64 V7 kernel and stock 1.80.3 vendor partition.

## Build target

From a new Linux Android build workspace with repo and the LineageOS 17.1 build prerequisites installed:

```sh
repo init -u https://github.com/LineageOS/android.git -b lineage-17.1 --depth=1
repo sync -c -j6 --no-tags --no-clone-bundle
git clone --branch xyauto/lineage-17.1 https://github.com/ItzHoffe/android_device_alps_ac8257_demo.git device/xyauto/yt5760b
source build/envsetup.sh
lunch lineage_yt5760b-userdebug
m -j8 systemimage
```

The expected output is `out/target/product/yt5760b/system.img`. The stock system partition limit is 3 GiB. This target covers system-image bring-up only. The inherited Jancar installation and repartitioning instructions apply to a different unit.

## Compatibility findings

The product selects a 64-bit primary zygote with 32-bit app support and requests VNDK 28 for the Android 9 vendor. The stock device manifest targets FCM level 3. V7 enables ARM compatibility and exposes binder, hwbinder, and vndbinder.

Graphics remains unresolved. The stock allocator 2.0 and composer 2.1 use hwbinder. Mapper 2.0 is a passthrough HAL. Its manifest advertises both architectures, but the inspected vendor image contains only the 32-bit mapper, gralloc and MediaTek EGL/GLES libraries. ARM64 clients need a compatible in-process mapper and graphics stack. Buffer interoperability, VINTF, SELinux, boot, and vehicle hardware still require validation.
