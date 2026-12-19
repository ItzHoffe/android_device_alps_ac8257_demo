# R32B revision 5 for YT5760B

Use the matching preflight, enforcing installer and R25m rollback as one set. This cumulative installer requires the original R31 system and vendor images. It cannot be applied over revision 4 or the standalone USB host add-on.

## Brightness labels

The [offline review](../led-review/README.md) traced startup ownership failures to generic sysfs labels. Revision 5 uses the existing sysfs_leds type for the LCD and button brightness paths under /devices/platform/leds-ac8x/leds. The compiled policy SHA-256 is 4dd3d12a102cad72768054dde43df585ecefc69b5e38fb3c4d7369dd826bbc3c. No allow rules changed and no permissive domains were introduced. The revision 4 system image is unchanged. The vendor file comparison found changes only in precompiled_sepolicy and vendor_sepolicy.cil across 1,129 entries.

The offline checks cover 137 focused and 220 regression assertions. On hardware, check both labels and ownership, boot denials, LCD dimming and bezel behavior before and after ACC wake.

## Recovery

The original OrangeFox R12.0 and landscape R2 recovery hashes are accepted. Preflight has no partition writes. The installer and rollback target only system and vendor. Keep system, vendor and userdata unmounted and stage outside userdata. Normal recovery and Android operation can write logs and settings. No package reboots automatically.

The rollback requires completed revision 5 images and restores the older permissive R25m system and vendor. It cannot repair arbitrary partial writes or revert userdata. Stop on any mismatch and keep the original backups. OrangeFox.sig signs the SHA-256 manifest separately from ZIP signing.

## Reproduction

Preserve the revision 4 inputs under r32b-rev4, and copy the led-review files into the sibling review5 directory. Keep the prior audit inputs, private templates and signing keys outside Git. Put image.sh, verify.py and package.sh into a fresh sibling r32b-rev5 directory. Export POLICY_BIN and SIGNING_KEY as in revision 4, then run bash image.sh and bash package.sh. The rehearsal uses copies of R31, checks rejection of altered input and compares complete destination hashes after install and rollback.

Run verify_local.py beside the exported packages, manifests, CIL snippets and logs with the original YT5760B-OrangeFox, YT5760B-R32 and YT5760B-R32B-rev4 output directories as siblings. The manifests identify this build. Fresh builds may produce different hashes.
