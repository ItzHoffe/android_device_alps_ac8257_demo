# R32B revision 8 for YT5760B

Use the matching preflight, installer and R25m rollback as one set. This cumulative installer requires the original R31 system and vendor hashes. It cannot be applied over revision 7. The original OrangeFox R12.0 and landscape R2 recovery hashes are accepted.

## Changes since revision 7

The [offline review](../init-followup/README.md) documents the historical startup failures. Revision 8 removes 12 rejected PPPoE, MBIM and test SIM property actions, the ignored duplicate bugreport service, 15 commands addressing three absent VoLTE services, and the denied request for a world-writable /data/misc/audio directory. The active bugreport shortcut, actual volte_imsm_93 service, one-second modem wait, radio cleanup, AudioFlinger and vendor HAL directory setup remain. No manual userdata changes are required.

The compiled SELinux policy matches revision 7. Its SHA-256 is d3bf5bdea0aad30a07b900689ca1992ae2ef7bea42205e9cd4b0e41f088dd270. There are zero permissive domains. Verification covers 381 prior policy assertions and six audio directory permission checks. The host init verifier checks the three changed scripts separately. It cannot establish runtime service behavior. The ATCI host registry limitation documented for revision 7 remains.

## Recovery

The preflight makes no partition writes. Installation and rollback target only system and vendor. Stage outside userdata with system, vendor and userdata unmounted. Recovery and Android can write settings and logs during normal use. No automatic reboot. Rollback requires completed revision 8 images and restores the older permissive R25m system and vendor. It cannot repair arbitrary partial writes or revert userdata. Stop on any mismatch. OrangeFox.sig signs the SHA-256 manifest separately from ZIP signing.

## Reproduction

Use a fresh r32b-rev8 folder beside r32b-rev7 in the private staging workspace. Copy review.py from init-followup into the build folder beside prepare.sh, image.sh, verify.py and package.sh. Retain the prior review7 policy tests, earlier inputs and private partition templates. Export POLICY_BIN and SIGNING_KEY as in revision 7. With pipefail enabled, run bash prepare.sh, bash image.sh and bash package.sh in order. Capture the first two logs as prepare.log and image.log. Filesystem comparison covers contents, symlink destinations, ownership, modes and extended attributes including labels.

Run verify_local.py beside the exported ZIPs, hashes, CIL and logs with the original YT5760B-OrangeFox, YT5760B-R32 and YT5760B-R32B-rev7 outputs as siblings. The checked-in manifests identify this build. Fresh builds may produce different hashes.

On hardware verify startup logs, audio, bugreport registration, modem readiness, cellular operation with a SIM and ACC resume. No startup time improvement has been measured.
