# YT5760B Android 11 bring-up

Experimental source branch from R44. Keep the existing 4.19.325 boot, vbmeta, recovery and userdata outside the update. No device writes are part of the build.

* Stage a verified read-only R44 system mount with python3 port18/stage.py MOUNT. File hashes are pinned. The ignored payload includes the device init files, PowerVR overlay, ACC, GPS, audio and projection helpers, and key layout.
* Run bash device/xyauto/yt5760b/port18/build.sh at the top of the dedicated synced 18.1 tree. This first pass builds development artifacts only. Check both ABI linker namespaces, VNDK 28, hardware AVC and the camera and Wi-Fi service paths before packaging.
* Validate the new platform and system_ext policy with the actual R44 vendor policy. vendor-acc.cil contains the vendor GPIO rules moved out of the old platform. Merge them before generating vendor policy. Never reuse the Android 10 platform policy or suppress neverallow checks.
* Release gating requires the private R44 identities, APK and APEX signature checks, enforcing policy, VINTF, image size and filesystem verification. Keep key material outside the tree.
* fox.py R44_DIR NEW_DIR creates an offline R44 payload only. With extra raw SYSTEM and VENDOR image arguments it produces unsigned paired packages with per-range source, payload and readback checks. Verify and sign only after release gating. A system/vendor rollback cannot undo Android 11 userdata migrations. Require a separate current userdata backup before a device test.
