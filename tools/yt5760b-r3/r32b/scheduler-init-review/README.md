# Offline review of R32B revision 6

Base c4a5d09. These candidates have not been packaged or run on the unit.

## Storage scheduler

Saved R27 through R30 boots each show two permission failures in /system/etc/init/lineage-iosched.rc lines 18–19. R30 audit events 537 and 538 identify init attempting setattr on scheduler labeled sysfs_mmcblk. The V7 hal-reopen.txt capture records the mmcblk0 physical DEVPATH used in scheduler.cil. Revision 6 retains the init commands and the generic block label for this path. No live revision 6 boot was available.

Use the existing sysfs_io_sched_tuneable type for the mmcblk0 scheduler attribute. The compiled diff adds one genfscon and changes no allow rules. Init gains open, write and setattr on this attribute. System server and untrusted_app still lack those permissions. Vendor init already has open, read, write and setattr on both types. The prefix checks keep nr_requests, read_ahead_kb, rotational and iosched under their original label. No scheduler algorithm is selected by this patch.

Policy SHA-256 changes from 4dd3d12a102cad72768054dde43df585ecefc69b5e38fb3c4d7369dd826bbc3c to d3bf5bdea0aad30a07b900689ca1992ae2ef7bea42205e9cd4b0e41f088dd270. There are zero permissive domains. 161 focused and 220 regression tests passed. All 119 historical type-based results are unchanged, including 87 denials. This inventory includes intentional blocks and old observations and does not count current boot failures. Keep ccci_mdinit access to /proc/bootprof and broad property reads denied without a demonstrated need.

## Android init

The active /odm/yt5760b-init.ac8257.rc in system has four errors reproduced with host_init_verifier. Remove the unsupported recursive chmod on /avm without granting world write. Drop unsupported mknod commands for Vcodec and devmap. The AC8257 kernel registers both through device_create. Preserve the existing device permission commands. Use radio as the single meta_tst user and preserve the group list, disabled flag and ATM trigger.

Two additional vendor candidates are independently reviewable. The AutoChips audio service block contains a misplaced mkdir already performed in the MediaTek 4.0 audio post-fs-data action with the same mode and ownership. Remove only the misplaced line. For atcid-daemon-u use system as the single user and retain wifi in the existing group list. Both selected UIDs follow the first name in each malformed directive. Validate factory diagnostics separately before relying on them.

The ODM and audio copies pass host_init_verifier. ATCI still produces one host registry error for vendor.mediatek.hardware.atci@1.0::IAtcid. The shipped vendor VINTF manifest declares version 1.0 and instance default. This does not verify runtime registration.

## Reproduction

In a fresh review7 directory in the private Ryzen staging workspace, copy these scripts and set POLICY_BIN to the host tool directory. Preserve the earlier review folders and revision 6 image inputs. Run bash verify.sh for policy tests. Mount revision 6 system and vendor images read-only with noload,nodev,nosuid,noexec at sys and ven. Run python3 init_review.py with assertions enabled to create scratch copies under candidate. Unmount both images afterward. For later packaging preserve original file metadata and SELinux labels.

On hardware confirm resolved scheduler path and label, permissions and boot logs. Verify audio, codec, and device nodes. No boot time or runtime improvement is assumed.
