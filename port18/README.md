# YT5760B Android 11 bring-up

Experimental source branch from R44. Keep the existing 4.19.325 boot, vbmeta, recovery and userdata outside the update. No device writes are part of the build.

* Stage a verified read-only R44 system mount with python3 port18/stage.py MOUNT. File hashes are pinned. The ignored payload includes the device init files, PowerVR overlay, ACC, GPS, audio and projection helpers, and key layout.
* Run bash device/xyauto/yt5760b/port18/build.sh at the top of the dedicated synced 18.1 tree. This first pass builds development artifacts only. Check both ABI linker namespaces, VNDK 28, hardware AVC and the camera and Wi-Fi service paths before packaging.
* Validate the new platform and system_ext policy with the actual R44 vendor policy. vendor-acc.cil contains the vendor GPIO rules moved out of the old platform. Merge them before generating vendor policy. Never reuse the Android 10 platform policy or suppress neverallow checks.
* Release gating requires the private R44 identities, APK and APEX signature checks, enforcing policy, VINTF, image size and filesystem verification. Keep key material outside the tree.
* fox.py R44_DIR NEW_DIR creates an offline R44 payload only. With extra raw SYSTEM and VENDOR image arguments it produces unsigned paired packages with per-range source, payload and readback checks. Verify and sign only after release gating. A system/vendor rollback cannot undo Android 11 userdata migrations. Require a separate current userdata backup before a device test.

## R46–R55 Android 11 source port

Use port18/prepare.sh in the dedicated 18.1 source tree. It checks the original R44
inputs and applies the Android 11 Bluetooth and framework patches. The older patches
under tools/yt5760b-r3 are Android 10 references. Do not apply those to Android 11.

* The product excludes the R44 ACC executable, init service and quiet jar. Soong builds
  the ARM64 daemon and the API 30 helper from source. The MT6357 layout maps the
  ignition pulse to WAKEUP and keeps the separate Goodix Power layout.
* Forked ACC workers set YT5760B_ACC_JVM. The Android 11 runtime suppresses JIT and
  profile saving only for marked standalone root workers. No Android 10 runtime
  library is installed. The ACC domain gains only the Wi-Fi Direct service lookup.
* The Bluetooth patch uses Android 11 connection policy and the stream handler lock.
  A delayed transport check can detach a single bonded A2DP peer after pause.
  Calls, a changed peer and interactive wake cancel the fallback. The receiver
  needs DEVICE_POWER from the sender.
* The bezel uses Android 11 floating-point brightness. Keep explicit timeouts,
  keypress-only mode and zero brightness. Check the physical LEDs when awake,
  dim, asleep and after resume.

After preparation, run python3 device/xyauto/yt5760b/port18/test-bezel.py
frameworks/base/services/core/java/com/android/server/power/PowerManagerService.java
as one command. Run the R54 sink test in a scratch directory with bt pointing
to the patched Bluetooth src/com/android/bluetooth/a2dpsink directory.

This is a source port. A fresh product build, release policy and hardware checks
are still required. The projection guard expects the R44 receiver package and
UID 10093 on user 0. Check the actual UID and dumpsys formats before relying on
automatic rearm. Test calls, rapid OFF/ON and two 158-second cycles with active
projection. Compare boot ID, suspend counters and SELinux denials after each wake.

The separate Android 10 runtime overlays for Bluetooth and Wi-Fi are not in
the R44 payload. Android 11 preparation applies the receiver, hands-free client,
AVRCP controller and focus settings directly to Bluetooth resources and enables
config_wifi5ghzSupport in ServiceWifiResources. Verify the compiled APK values
before packaging. The resource flag alone does not establish hardware support.
