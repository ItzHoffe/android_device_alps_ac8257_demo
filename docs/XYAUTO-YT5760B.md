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

## Open connectivity issues

On the YT5760B running the ARM64 LineageOS 17.1 R4 test build, the owner reports that Wi-Fi and Bluetooth do not work. The causes are still unknown.

- **Wi-Fi** — Check network discovery, connection and data transfer after startup and after ACC wake.
- **Bluetooth** — Check discovery, pairing, audio and reconnection after ACC wake. The earlier Object Push database investigation did not establish whether the radio works.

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

## Bezel Power and ACC wake

The original bezel Power test could blank the display, but Goodix stopped reporting input after the LVDS blank sequence cut the shared supply. Keeping the touchscreen active in software still produced I²C errors at `0x5d`. The test kernel retained the supply and armed the Goodix interrupt while the display was blank and ACC was on. Both bezel Power presses then worked on the same boot. A quick ACC cycle and a longer key-off cycle also brought back the display and touch on the same boot, with zero kernel suspend attempts during those cycles.

Factory XYAuto on Linux 4.9 and stock XYAuto userspace on V7 both recorded EINT 144 pending on wake from deep sleep. The V7 capture recorded 64.6 seconds in suspend and a PMIC power-key press at wake. The LineageOS V7 kernel already configures EINT 144 for wake and checks for a pending event before entering suspend.

### R13 deep-sleep test passed on 18 December 2026

[R13 integration sources and offline verification](../tools/yt5760b-r3/R13.md)

On the YT5760B, the R13 test adapter acknowledged the MCU standby request over `/dev/ttyS2` and asked Android to sleep. The kernel recorded **178.7 seconds in deep sleep**, one successful suspend and zero suspend or resume failures. ACC ON triggered a PMIC wake with EINT 144 pending. The adapter received the MCU's ACC ON message and notified HeadunitRevived.

The launcher returned, touch worked and the Power-key wakelock cleared. The boot ID stayed the same through the final check about 150 seconds after wake. This was one complete ignition cycle. Earlier builds restarted after wake, and this test did not isolate the cause of those restarts.
