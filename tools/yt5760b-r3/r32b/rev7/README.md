# R32B revision 7 for YT5760B

Use this preflight, installer and R25m rollback as one set. The cumulative installer requires the original R31 system and vendor images. It cannot be applied over revision 6. The original OrangeFox R12.0 and landscape R2 recovery hashes are accepted.

## Changes since revision 6

The [scheduler and init review](../scheduler-init-review/README.md) covers the evidence and scope. The eMMC scheduler path now uses sysfs_io_sched_tuneable. The policy comparison found one added genfscon and no changes to allow rules. The scheduler algorithm is unchanged. The compiled policy SHA-256 is d3bf5bdea0aad30a07b900689ca1992ae2ef7bea42205e9cd4b0e41f088dd270. All 381 policy checks passed with zero permissive domains.

In the active ODM script on system, remove the invalid recursive chmod on /avm and two unsupported mknod commands for kernel-registered devices. Set the meta_tst user to radio. On vendor, set the ATCI user to system and remove the misplaced duplicate audio directory command. The existing post-fs-data action creates that directory. The two services keep their group lists and start conditions.

The ODM and audio scripts pass the host verifier. The ATCI user syntax error is resolved. The host verifier still lacks the MediaTek ATCI interface in its registry. Vendor VINTF declares it. Verify actual registration and factory diagnostics on hardware. Check boot logs, scheduler label, audio, codec and device nodes. No hardware performance or stability result is implied.

## Recovery

Preflight makes no partition writes. Installation and rollback target only system and vendor. Stage outside userdata with system, vendor and userdata unmounted. Android and recovery may write settings and logs during normal use. No automatic reboot. Rollback requires the completed revision 7 state and restores the older permissive R25m system and vendor. It does not repair arbitrary partial writes or revert userdata. Stop on any mismatch. OrangeFox.sig signs the SHA-256 manifest separately from ZIP signing.

## Offline reproduction

Use a fresh r32b-rev7 directory beside r32b-rev6 in the private staging workspace. Copy the scheduler-init-review scripts and CIL to sibling review7 and copy init_review.py into r32b-rev7 too. Retain the prior review inputs and private partition templates. Export POLICY_BIN and SIGNING_KEY as in revision 6. With pipefail enabled, run bash prepare.sh, bash image.sh and bash package.sh in order. Capture the first two logs as prepare.log and image.log. The image comparison checks contents, symlink destinations, ownership, modes and extended attributes including labels. Only three init files and two policy files changed across 5,841 paths.

Run verify_local.py beside the exported ZIPs, hashes, CIL and logs with the original YT5760B-OrangeFox, YT5760B-R32 and YT5760B-R32B-rev6 outputs as siblings. The checked-in manifests identify this build. Fresh builds may produce different hashes.
