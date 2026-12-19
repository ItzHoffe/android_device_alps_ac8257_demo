# YT5760B R32B revision 3

Use the preflight, installer and R25m rollback in this folder together. The preflight expects original R31 system and vendor images. This is a cumulative package for R31. It will reject a standalone USB add-on or an already installed R32B revision. The installer targets only system and vendor. Recovery, boot, vbmeta and userdata are outside its write targets. OrangeFox itself and Android may still save logs and settings. No automatic reboot is requested.

## Audio policy

Revision 3 allows mtk_hal_audio to open and read the sysfs_boot_mode file type. This addresses an enforcing denial seen in historical R26 through R30 logs. No additional write permission or audio routing changes were made. There is no live test of the effect on playback. The policy remains enforcing with no permissive domains. All 321 policy assertions passed. The compiled policy SHA-256 is 53443a40a1fd746915297d843af20ea06e6c76fb3160c79e792ad60e1961f1ac.

The revision 2 system image is unchanged, including ACC logging, the USB host declaration and previous Android userspace changes. Both thermal property read access and prior GPU and camera permissions are retained. Across 1,129 vendor paths only vendor_sepolicy.cil and precompiled_sepolicy changed. Ownership, modes and extended attributes matched.

## Recovery compatibility

The packages accept the original OrangeFox R12.0 and landscape R2 partition hashes. They do not install OrangeFox. Keep system, vendor and userdata unmounted and use staging outside userdata. If a check fails, stop and inspect the mismatch. The rollback restores R25m, including its older permissive configuration. It cannot undo subsequent Android changes to user data or repair arbitrary partial writes.

OrangeFox.sig is the detached signature over OrangeFox.sha256. It is separate from ZIP signing. Verify all archives as a set. No head unit was used for this offline build.

## Rebuilding from the private staging workspace

Keep the verified [revision 2](../rev2/README.md) inputs in r32b-rev2. Copy the [audio policy review](../audio-policy-review) scripts and rule to a sibling directory named review3. Preserve the earlier policy controls and private r2 templates.

Copy image.sh, verify.py and package.sh into a fresh sibling r32b-rev3 directory. Export POLICY_BIN for the host SELinux tools and SIGNING_KEY for the local DER release key. Run bash image.sh and then bash package.sh in that directory. The system image is a read-only input through a symlink. The vendor image is a separate copy. Keep keys, firmware and backups out of Git.

Run verify_local.py beside the three ZIPs, manifests, policy snippets and test logs with the original YT5760B-OrangeFox, YT5760B-R32 and YT5760B-R32B-rev2 output directories as siblings. The checked-in manifests identify this offline build. Fresh builds may differ due to filesystem and ZIP timestamps.

The offline rehearsal rejected an altered R31 input, verified ten install and fifteen rollback ranges and reproduced the R25m target hashes. Physical audio testing remains pending.
