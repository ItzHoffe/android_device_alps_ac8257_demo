# R32B revision 2 for YT5760B

Use this set together. The preflight expects the original R31 system and vendor. This package supersedes the earlier uninstalled R32B build. It is not an incremental update from R32B. The USB host declaration is already included. Both original OrangeFox R12.0 and the landscape R2 image are accepted by full partition hash. The packages do not install recovery.

## Changes since R32B

- The ARM64 ACC helper writes to Android logd through liblog. Its diagnostics use the yt5760b-acc tag. The helper no longer tries to open /dev/kmsg. Its kernel-log access remains denied. All 37 required imported symbols resolved against the baseline libraries.
- The merged HAL service can read and map the mtk_thermal_config_prop property type. No thermal property writes were granted. Nothing relabels .settings or changes thermal thresholds.
- Compared 4,712 system paths and 1,129 vendor paths. Only /system/bin/yt5760b_acc and the source and compiled vendor SELinux policy files changed. Ownership, modes and labels are unchanged. The earlier codec, GPS, Bluetooth, USB host and graphics policy changes are retained.

## Verification and limits

The policy passed 220 baseline and 27 additional checks with no permissive domains. File-based rehearsals exercise the range checks, install and rollback. Recovery hash checks run separately using both approved images and invalid inputs. OrangeFox.sig is a detached signature over OrangeFox.sha256. It is not a recovery ZIP signature.

Only system and vendor are write targets. The preflight has no partition writes. For a future install keep system, vendor and userdata unmounted and keep packages outside userdata. The rollback is for this exact revision and restores R25m, including its older permissive configuration. It cannot reverse Android userdata changes or arbitrary interrupted writes. Keep the current backups. No live boot, thermal behavior, projection or sleep testing was performed for this revision.


## Rebuild with the private Android workspace

The manifests record the verified offline build. Work in a fresh staging directory, keeping the previous R32B and R25m inputs intact. ZIP timestamps and filesystem metadata can change checksums on rebuild.

1. Prepare the [R32B baseline](../README.md) with its original ACC binary from commit 4fc4914. Keep its verified images and policy inputs under r32b. The installer still takes the original R31 partition pair as its input.
2. Stage the [policy checks](../selinux-followup/README.md) in r32-review2. Place the original helper extracted from the R32B system image at r32-review2/yt5760b_acc. Build the new helper with the current [ARM64 script](../../build-arm64.sh) in r32-review2/pinned using the verified R32B system image. Run verify_imports.py from that directory.
3. In a fresh sibling directory r32b-rev2 copy image.sh, verify.py and package.sh. Export POLICY_BIN and SIGNING_KEY to point to the local SELinux host tools and private DER signing key. Run bash image.sh then bash package.sh. The scripts use the existing private partition templates, public verification key and rollback inputs. Keep signing keys and device archives out of Git.
4. To check a local copy, place verify_local.py beside the three ZIPs, manifests, policy snippets and test logs. Keep the original YT5760B-R32B, YT5760B-R32 and YT5760B-OrangeFox output directories as siblings. Run python3 verify_local.py.

The revision 2 rehearsal rejected corrupted input and checked ten installation ranges and fifteen rollback ranges. Both target images matched their expected hashes after each operation.
