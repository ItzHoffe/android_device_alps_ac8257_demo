# R34 for YT5760B LineageOS 17.1

OrangeFox R2 test only. R33 system and vendor are the required source. Use the read-only preflight with those partitions and userdata unmounted. A normal mount can change ext4 metadata after the baseline was built. Stop on any mismatch and compare the affected ranges against R33 before installation. Never skip the digest guards. The R25m rollback requires completed R34 images and restores permissive system and vendor. It cannot repair arbitrary partial writes or undo Android userdata activity. The signature covers the SHA-256 manifest.

## Changes

R33 reached the AVC decoder, which was denied map on /dev/Vcodec. Only mediacodec receives map on Vcodec_device. No changes to seccomp, DRM, global enforcement or other domains.

R33 had two persistent GPS wake locks and a late AudioMix lock while Android reported Asleep. USB preloader appeared around 138 seconds after screen-off. The reset reason did not identify a driver. R34 tests whether letting Android shut down GNSS cleanly permits suspend before that reset. No reset timer or watchdog is modified.

The ACC worker now acknowledges its parent before waiting on framework readiness. The location service accepts a root-only Binder token through the existing GPS command path, with the regular permission checks still in place. It tracks all registered GPS clients. Only LibreHU-only requests with a noninteractive display and live ACC lease qualify. The GNSS handler runs the existing disable and cleanup path and keeps the emergency override. ON, interactive wake, loss of the worker or another GPS client restores normal framework decisions. No Location setting is changed. Bluetooth keeps the R33 idle scan guard.

## Build and verification

In the Ryzen staging tree use a fresh r34 folder next to r33 with copies of its R32.system.img, R32.vendor.img and meta.json. R32 is the internal staging filename. Use the original build tree read-only at tree and an isolated writable overlay at merged. Generate cmds from the overlay root with the archived Ninja graph using the command below.

```sh
prebuilts/build-tools/linux-x86/bin/ninja -f out/combined-lineage_yt5760b.ninja -t commands out/target/product/yt5760b/system/framework/oat/arm64/services.odex > ../cmds
```

The step selection is specific to this graph. Inspect it before using any other source snapshot. Run framework.sh, dexcheck.py and build.sh from staging with the parent AccGps.java, empty sys, original and ven mountpoints and the local SIGNING_KEY path. Framework changes are in patch.py. Test34 is a simulation of the handler logic and cannot validate a live Binder call or physical suspend.

## Unit checks pending

Test AVC projection, GPS fixes, both GPS locks, Bluetooth, audio and a 158-second ACC OFF interval with SELinux enforcing. Use dumpsys location to check ytAccLease, libreHuOnly and gpsEnabled during OFF and ON. Check that the suspend success counter rises with the same boot ID. Check fast ON cancellation, GPS navigation after wake, and an independent GPS client. Keep the R25m rollback available.
