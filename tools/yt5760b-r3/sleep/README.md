# R23B on the YT5760B

R23B updates the existing R22 system image. Keep the matching R21 kernel and DDK 1.11 vendor environment. The repository excludes firmware, driver binaries, private backups and credentials. See the [on-unit results](../../../README.en.md).

The ACC adapter starts a bounded worker 2, 10 and 26 seconds after a
standby acknowledgement if the CPU is still running. A real ACC ON, a
resume or UART loss cancels its process group. The worker takes no wake lock.

* HeadunitRevived can register after the screen has gone dark. In the
  examined receiver build, SCREEN_OFF releases the ten-minute boot lock
  when LibreHU Service is installed. The worker checks for Android sleep
  and a matching package UID and partial lock before retrying SCREEN_OFF
  for registered receivers in that package only. It never force-stops the app.
* Bluetooth RX interrupted suspend in the captured kernel trace. The trace
  did not identify the HCI packet type. The worker cancels an active
  classic inquiry only while asleep with the adapter on and disconnected.
  Other incoming traffic may still prevent sleep. No driver timeout or
  Bluetooth enable setting changes.
* A completed late screen-off broadcast returns status 23. Later checks in the same cycle inspect Bluetooth only. Active HFP, A2DP, sink or headset-client profiles prevent inquiry cancellation.
* The media bridge adjusts DSP gain at steps 1–4 on the 15-step route. Zero, mute and steps 5–15 retain their previous behavior.
* The staging tool checks both Vulkan HAL hashes, ELF imports, namespace visibility and companion DDK libraries. It adds the HALs to the system image's GPU overlay, declares the Vulkan features and selects `ro.hardware.vulkan=librehu`.

## Offline verification and staging

1. Run `bash run-tests.sh` from the parent directory and `python3 sleep/sleep_test.py` with a JDK available.
2. Build the ARM64 adapter using the parent directory's `build-arm64.sh` with its Bionic and R3 inputs. In a clean build directory run `bash /path/to/sleep/build-java.sh` with `R8_JAR` pointing to the SDK D8/R8 jar. Keep `yt5760b_acc`, `yt5760b-media.jar` and `yt5760b-quiet.jar` together.
3. On Linux with e2fsprogs and binutils, run the command below from that directory. Use regular offline files. Keep the original R22 image for rollback.

```sh
python3 /path/to/sleep/stage.py R22.img vendor.ext4 librehu_gpu_ddk111_twrp.zip
```

The script verifies the raw 3 GiB R22 baseline, creates a new `r23b.img`, checks installed bytes and labels, then runs a read-only filesystem check. Filesystem timestamps can differ across builds. A mounted image may have different ext4 metadata. Recheck exact preimage hashes before generating incremental packages.

## Vulkan probe

Build `vkcheck.c` with the Android NDK for `aarch64-linux-android29` and `armv7a-linux-androideabi29`, linking `-lvulkan`. Run each executable before and after sleep. A passing run reports the GPU, API version and 4,096 matching pixels and exits with status zero.
