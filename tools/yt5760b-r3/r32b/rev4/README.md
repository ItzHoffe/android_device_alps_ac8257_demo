# R32B revision 4 for YT5760B

Use the revision 4 preflight, installer and R25m rollback as one set. The installer expects the original R31 system and vendor. It is cumulative and cannot be applied over revision 3 or the standalone USB host add-on.

## WMT change

During early boot vendor_init waits up to five seconds for /dev/wmtdetect after loading the connectivity driver. Earlier enforcing logs recorded a metadata denial followed by a timeout. Revision 4 adds getattr only for vendor_init on wmtdetect_device character nodes. Existing setattr permission is unchanged. Open, read, write and ioctl remain blocked. The wait and driver initialization sequence are unchanged.

The compiled policy has SHA-256 f4718e517686519c8461b5ad281c93bd92fc25144134496ee34a1e566a58bd7a. The policy comparison found only this metadata permission change. No permissive domains were introduced. The revision 3 system image remains byte-identical. The audio boot-mode rule, thermal property read, ACC logging and USB host feature are retained.

## Recovery

The original OrangeFox R12.0 and landscape R2 partition hashes are accepted. No recovery image is installed. The preflight has no partition writes. Installation and rollback target only system and vendor, leaving boot, recovery, vbmeta and userdata outside the write targets. Keep system, vendor and userdata unmounted and stage outside userdata. Normal recovery and Android activity may write logs and settings. There is no automatic reboot.

The rollback targets R25m and restores its older permissive configuration. It cannot undo userdata changes or repair arbitrary partial writes. If a check fails, inspect the mismatch before any further writes. Keep the existing backups.

OrangeFox.sig is the detached signature of OrangeFox.sha256, separate from recovery ZIP signing. File-based tests cannot establish a real startup-time improvement. Future checks should capture WMT module load and wait times, enforcing mode, any new denials, Wi-Fi and Bluetooth behavior, and comparable total boot times.

## Rebuilding from the private staging workspace

Keep the [revision 3 inputs](../rev3/README.md) under r32b-rev3. Copy the [WMT review](../wmt-review) scripts and rule to a sibling directory named review4. Preserve review3, the older policy controls and the private partition templates.

Place image.sh, verify.py and package.sh in a fresh sibling r32b-rev4 directory. Export POLICY_BIN for the host policy tools and SIGNING_KEY for the local DER release key. Run bash image.sh followed by bash package.sh. The policy comparison requires libsepol.so.2. The system image is a read-only input through a symlink. Keep private keys and firmware outside Git.

Run verify_local.py beside the ZIPs, manifests, policy snippets and logs with the original YT5760B-OrangeFox, YT5760B-R32 and YT5760B-R32B-rev3 output directories as siblings. The checked-in manifests identify the tested offline build. Fresh builds may produce different hashes.

All 331 policy checks passed. The file-based rehearsal rejected altered input, checked ten installation ranges and fifteen rollback ranges, and reproduced the R25m target hashes.
