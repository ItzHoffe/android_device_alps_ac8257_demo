# R32B revision 9 for YT5760B

Use the matching preflight, installer and R25m rollback as one set. This cumulative installer requires the original R31 system and vendor hashes. It cannot be applied over revision 8. Both the original OrangeFox R12.0 and landscape R2 recovery hashes are accepted.

## Changes since revision 8

The [offline review](../import-review/README.md) covers the evidence for five changes.

- Remove two redundant relative imports. The USB and power HAL scripts retain their working load paths.
- Remove five references to missing update, AEE, VoLTE and MAL scripts. Keep the modem import last.
- Drop the rejected global swappiness write of 150. Preserve lz4, swapon_all, 75% zram sizing and the three cgroup values of 100.
- Remove the obsolete internal_sdcard directory creation and chmod requests. Preserve active storage mount configuration.
- Remove the denied legacy /data/misc/log directory request. Android logging still uses /data/misc/logd.

The one-second modem delay is retained. The SELinux binary matches revision 8 with SHA-256 d3bf5bdea0aad30a07b900689ca1992ae2ef7bea42205e9cd4b0e41f088dd270. There are zero permissive domains. The review includes 381 existing policy checks and ten additional permission checks. No change was made to eMMC protection or USB gadget binding.

## Recovery

The preflight makes no partition writes. Installation and rollback target only system and vendor. Stage outside userdata with system, vendor and userdata unmounted. Recovery and Android can write settings and logs during normal use. No automatic reboot. Rollback requires completed revision 9 images and restores the older permissive R25m system and vendor. It cannot repair arbitrary partial writes or revert userdata. Stop on any mismatch. OrangeFox.sig signs the SHA-256 manifest separately from ZIP signing.

## Reproduction

Use a fresh r32b-rev9 folder beside r32b-rev8 in the private staging workspace. Copy review.py from import-review into the build folder beside prepare.sh, image.sh, verify.py and package.sh. Retain the prior review7 policy tests, earlier inputs and private partition templates. Export POLICY_BIN and SIGNING_KEY as in revision 8. With pipefail enabled, run bash prepare.sh, bash image.sh and bash package.sh in order. Capture the first two logs as prepare.log and image.log. Filesystem comparison covers contents, symlink destinations, ownership, modes and extended attributes including labels.

Run verify_local.py beside the exported ZIPs, hashes, CIL and logs with the original YT5760B-OrangeFox, YT5760B-R32 and YT5760B-R32B-rev8 outputs as siblings. The checked-in manifests identify this build. Fresh builds may produce different hashes.

On hardware verify startup logs, active lz4 swap, removable storage, logging, USB ADB, power HAL, cellular operation and ACC resume. No startup time improvement has been measured.
