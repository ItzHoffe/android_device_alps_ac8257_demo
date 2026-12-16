# XYAuto YT5760B — experimental LineageOS 17.1 system image

This device configuration is based on LibreHU commit `12a89d546934d230f84e77c3fe26dc4eea12834e`. The test platform is the XYAuto YT5760B with the ARM64 V7 kernel and stock 1.80.3 vendor partition. The locally patched LineageOS 17.1 image reached Home on the test unit.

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

The stock allocator 2.0 and composer 2.1 use hwbinder. Mapper 2.0 is a passthrough HAL, and the stock graphics files inspected were 32-bit. The local EGL test pairs DDK 1.11 with both EGL/GLES architectures and an ARM64 mapper. SurfaceFlinger runs as a 32-bit process, while the primary Zygote is 64-bit. An explicit `mtk` EGL suffix and private ARM32 compatibility libraries for the legacy fence and unwind calls let SurfaceFlinger start. The live compositor reported PowerVR Rogue GE8300, OpenGL ES 3.2, DDK `1.11@5425693`. Vulkan was omitted. ARM64 app rendering and cross-architecture buffer interoperability still need hardware validation.

The local startup correction gives userdata its own Android 10 fstab mount step so an unrelated mount failure cannot suppress the startup event. The audio overlay retains the standard volume curves and filters seven XYAuto-only stream names rejected by Android 10. The existing XYAuto API correction module also needed to skip its API 28 override on LineageOS. The unit retained API 29 after a restart.

## App crashes with existing XYAuto userdata

LineageOS reached Home with the existing XYAuto `/data`, but several processes produced “has stopped” or “keeps stopping” dialogs. The Android crash reports identified these failures:

- Google Play services failed the `android.permission.LOCATION_HARDWARE` check when opening Context Hub. Google Search and Google Partner Setup could not resolve the `com.google.android.gsf.gservices` provider.
- Bluetooth's Object Push provider tried to open the stock file-transfer history database, `btopp.db`, as version 1. The stock database reported version 2. A checked copy accepted version 1 with its tables and rows intact. The pairing database was left alone. [LineageOS Object Push provider](https://github.com/LineageOS/android_packages_apps_Bluetooth/blob/lineage-17.1/src/com/android/bluetooth/opp/BluetoothOppProvider.java)
- The stock Downloads database reported version 112 without the `mediastore_uri` column LineageOS had already expected by version 111. Adding the missing nullable column let Downloads launch and preserved the five existing records. [LineageOS Downloads migrations](https://github.com/LineageOS/android_packages_providers_DownloadProvider/blob/lineage-17.1/src/com/android/providers/downloads/DownloadProvider.java)

The test backed up both databases before changing them. Play Store also failed on the missing Google Services Framework provider. The affected Google apps were temporarily disabled with their original enabled states recorded for rollback. Google functionality still needs a compatible Android 10 services stack.

## Open hardware checks

- **Bezel Power wakes only when the touch controller can report it.** A first press blanks the display, and the second press produces no input event. The Goodix driver normally sleeps on framebuffer blank. Setting `mtk_tpd.sleep_on_blank=0` kept the driver active, but the live test still failed. The LVDS blank sequence also cuts `LCM_POWER_EN_PIN`, and the kernel logged a Goodix I²C NACK and timeout at `0x5d`. Check the panel supply and Goodix interrupt together before changing the Android key map. Home, Back, Volume Up, Volume Down, and touchscreen events were recorded with the display awake.
- **ACC OFF/ON can boot LineageOS again instead of resuming.** One 20-second ignition cycle returned to Home with a different Linux boot ID. The saved boot reason was `reboot`, the preloader USB port appeared, and pstore contained no retained crash. In a separate attempt after locking the screen, ADB returned briefly with the same boot ID while the panel stayed dark. The test kernel already has the V7 pending-ACC wake guard. The LineageOS adapter updates the Goodix ACC gate, and it does not implement XYAuto's full Android/MCU standby sequence. Capture the last ACC frames and suspend events to distinguish a power cut from a reset, and investigate display resume separately from boot continuity.
