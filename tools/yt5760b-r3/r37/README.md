# R37 OrangeFox R2 test for YT5760B

Offline candidate only. No live performance or function results yet.

## Order matters

1. Start with R36 system/vendor and the R21 boot image. Verify the signed OrangeFox manifest, boot ZIP checksums, unit identity and partition hashes. Use OrangeFox R2, stable power and external or RAM staging. Unmount system, vendor and userdata. Run the preflight. If it rejects metadata changed by mounting, stop and compare with the baseline. Do not ignore a mismatch.
2. Install the system/vendor ZIP first, then the separate R37 boot test ZIP in the same recovery session. The first installer requires the original R21 boot hash. The graphics test needs both packages. Neither writes vbmeta, recovery or userdata.
3. For rollback from completed R37, restore R21 boot first, then run the R25m rollback. That restores the older permissive system/vendor and requires the original boot hash. Do not use the R25m ZIP as a general partial-write recovery tool. No ZIP restores app data.

## Changes

The saved R24 projection log shows OpenHeadunit using timeline fence ioctls 0x5700 and 0x5701. R36 blocked access to debugfs. R37 preserves that prohibition. The companion kernel (Ryzen branch yt5760b-los17-r37-sync, 6dbf1e2463) exposes the existing timeline file operations as /dev/sw_sync. Android libsync already falls back to this device. Each open has a private timeline. Vendor init sets mode 0666 and SELinux permits the untrusted_app domain to open the existing sw_sync_device type and issue those two commands. This affects other apps sharing that domain. No generic debugfs permission, software decoder or codec order change. Restore native window metadata defaults and label the existing vendor wait-for-keyframe switch for the hardware decoder.

The GNSS provider allows five minutes of cold acquisition before a silent retry. On interactive standalone starts it can reuse an enabled network provider's non-mock fix under five minutes old with accuracy up to 10 km. No coordinates are logged and this seed is never reported as a satellite fix. A network provider may be absent. Peak C/N0, ephemeris and seed counts are diagnostic. One satellite outdoors on R36 also warrants checking antenna reception if this persists.

The signed packages include the pinned ARM64 read-only verifier. Four range reads can run concurrently. All 242 input hashes and changed payloads must pass before writes. Writes and their readbacks remain sequential. Whole system and vendor hashes run concurrently afterward. Real speed depends on storage. No on-device time measured.

## Reproduction and verification

Follow R36 staging on Ryzen, mounting the archived sources read-only. Use stage.sh, images.sh and package.sh with the restricted signing key path in SIGNING_KEY and the existing fastverify binaries. The generator uses the archived R36 and R32B tooling. Run verify_local.py beside the packages with the R36 artifacts and R25 public key available. Apply sw_sync.patch to fddc34448e and build with the R21 toolchain and config in a fresh output directory. Capture the yt_sync_register System.map entry and Image.gz SHA-256 in registration.txt. Run boot37.py with the R21 SDK root from the R37 output folder. Run test_boot.py there with Linux Python.

Both image sets passed scratch install, rollback and bad-input tests. The system/vendor rehearsal used the host verifier compiled from the same source. On the unit check enforcing, actual device permissions, OMX.MTK.VIDEO.DECODER.AVC with a usable dashboard, real GPS location and TTFF, then same-boot ACC wake.
