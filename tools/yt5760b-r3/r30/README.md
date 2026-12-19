# R30 enforcing test for YT5760B

## Findings from R29

UiModeManagerService.updateSystemProperties failed in system_server while publishing persist.sys.theme. The kernel logged a theme_prop property_service set denial for that PID. Android 10 grants this access in system/sepolicy/private/system_server.te.

NetworkStack failed to look up netd and called getInterfaceVersion on a null INetd. Android 10 system/sepolicy/private/network_stack.te grants discovery and binder_call. The compiled R29 policy denied both discovery and the forward Binder call. Only discovery failed in the saved trace. The call is needed immediately afterward. Transfer, descriptor use and reverse calls were already covered. R30 adds only these two permissions and the theme write.

Phone and System UI logged DeadSystemException after the framework failure. No separate permission change is indicated for them. The diagnostic window ends before a successful first boot, so later startup failures remain possible.

## Follow-up findings

* media.codec repeatedly aborted in OMXNodeInstance.cpp at the callback dispatcher thread join check. No matching SELinux denial was identified. Check whether it recurs on a stable framework and verify media playback and projection.
* The vendor thermal_manager oneshot exited with status 255 after a denied read/write on .settings labeled vendor_data_file. This is separate from the Android thermalservice registration. Verify the expected settings path, file label and active thermal management before extended use. No generic vendor data access was added.
* vendor.ccci3_fsd also exited with status 255. Legacy init entries for camera, vehicle functions and other vendor helpers lacked executable files or process contexts. The saved logs do not establish that they block Home. Boot animation and camera processes also logged GPU or property access denials.

## Build and verification

Follow the R29 build layout with a fresh r30 directory. Supply the verified R29.system.img with the installed mount metadata and the R25m metadata delta meta.json outside Git. Keep the matching R29 vendor image in the sibling r29 directory. Export R as the absolute output directory. In the mounted Android build tree in a private mount namespace run

```sh
set -eu
bash "$R/compile.sh"
bash "$R/regression.sh" > "$R/checks.log"
bash "$R/image.sh"
```

Exit the namespace to release read-only mounts. Run bash package.sh in r30 with the signing account. Verify the detached SHA-256 manifest signature against the pinned certificate.

Run a fresh read-only OrangeFox preflight after unmounting system, vendor and userdata. Stop on any mismatch. The test only changes vendor. Rollback restores R25m system and vendor and does not restore userdata. Confirm enforcing, stable system_server, Home, NetworkStack, media, GPS, Android Auto and same-boot ACC wake on hardware before accepting this build.
