# R32B offline test for YT5760B

[Revision 2](rev2/README.md) supersedes this baseline for testing. Use its matching install and rollback manifests.

R32B replaces the earlier R32 test package for the original R31 baseline. It includes the existing R32 changes, the AOSP USB host feature XML and three SELinux permissions. It retains enforcing policy without permissive domains. No separate USB add-on is needed. The standalone USB add-ons change the input hash, so revert any installed add-on using its own matching rollback before using this preflight.

The only new vendor permissions relative to R32 are bootanim search on gpu_device directories, camhal3lite map on gpu_device character devices and mtk_hal_camera map on atc_backcar_prop files. Camera behavior remains untested. The system feature should allow OpenHeadUnit to detect host support. Actual wired projection requires a phone test on the four-pin host port.

## Package scope

The preflight is read-only and requires R31 system and vendor. Use only the matching install and rollback in this folder. The installer targets system and vendor. The rollback targets the verified R25m images, including their older permissive configuration. It is for R32B and cannot undo normal Android writes to userdata or repair arbitrary partial writes. If interrupted, stay in recovery and check the actual range hashes first.

All three scripts accept only the two approved full-partition recovery hashes, the original OrangeFox R12.0 and its landscape R2 variant. Neither recovery is inside the packages. They retain the original board, unit, boot, vbmeta and partition guards. System, vendor and userdata must be unmounted. Do not stage the ZIP on userdata. No automatic reboot.

## Offline evidence

The SHA256 manifest has a detached signature from the existing release key on Ryzen. This is separate from ZIP signature verification in recovery. The file-based rehearsal exercises the range checks and writes, with device-specific checks tested separately. The original R32 package files remain separate. No on-device R32B or OrangeFox R2 test was performed.


## Rebuilding in the existing private workspace

Start with the exact [R32 inputs](../r32/README.md) and original private R31 and R25m images. The R32 vendor policy and system hashes are pinned. The Bluetooth helper matches commit ec1f1f3. The later rapid-reversal experiment is separate.

1. From the Android build tree run the [SELinux verification](../r32/selinux/verify.sh) with R pointing to the existing absolute r32 directory and candidate.cil in its audit directory. Use the same Android 10 host tools and policy inputs.
2. Copy the contents of usb into a new sibling r32usb directory. Run bash build.sh there to add the USB host declaration and compare the system files. This needs loop-mount access on Linux.
3. In a separate fresh sibling r32b directory copy image.sh, pack.py, test32.py and package.sh. Set SEPOLICY_ANALYZE to the host tool path and SIGNING_KEY to the local DER signing key path. Run bash image.sh followed by bash package.sh. The existing private workspace supplies the r2 templates, partition metadata, public.pem and baseline files. Never commit signing keys or private inputs.
4. The manifests here record the offline build. Fresh ext4 timestamps and ZIP metadata may change hashes. Keep new outputs separate. Run verify_local.py alongside the ZIPs with the original YT5760B-OrangeFox and YT5760B-R32 output folders as siblings.

The offline rehearsal rejected an altered R31 input, passed preflight, installed nine ranges and restored fifteen ranges to R25m. All 220 policy checks passed. The two recovery hashes are checked separately from simulated image writes.
