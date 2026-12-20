# R32B revision 6 for YT5760B

Use the matching OrangeFox preflight, installer and R25m rollback together. This cumulative installer requires the original R31 system and vendor hashes. It cannot be installed over revision 5. The preflight makes no partition writes. Both the original OrangeFox R12.0 and landscape R2 recovery hashes are accepted.

## Directory ownership

The [offline review](../net-init-review/README.md) found four board commands that conflicted with platform initialization. Revision 6 removes two duplicate Wi-Fi mkdir commands from /vendor/etc/init/hw/init.connectivity.rc and two DHCP ownership commands from /odm/yt5760b-init.ac8257.rc in the system image. Android init retains mode 0770 and wifi:wifi on the Wi-Fi and sockets directories, and 0770 dhcp:dhcp on the DHCP directory. Vendor Wi-Fi setup, legacy supplicant paths and the separate DHCPv6 setup remain unchanged.

The compiled SELinux policy is identical to revision 5. No additional permissions are granted. Filesystem comparisons cover contents, symlink destinations, mode, owner, group and extended attributes including SELinux labels. The four existing ODM parser errors documented in the review remain unchanged.

## Recovery

Only system and vendor are write targets. Keep userdata, vendor and system unmounted and stage outside userdata. Normal Android and recovery activity may write logs and settings. There is no automatic reboot. Rollback requires the completed revision 6 state and restores the older permissive R25m system and vendor. It cannot repair arbitrary partial writes or revert userdata. Stop on any mismatch. OrangeFox.sig signs the SHA-256 manifest separately from ZIP signing.

## Reproduction and follow-up

Use a fresh r32b-rev6 staging folder beside the original revision 5 build, older policy inputs and private partition templates. Copy image.sh, verify.py and package.sh here and put the review script under net-init-review/review.py inside staging. Set POLICY_BIN and SIGNING_KEY as in revision 5. Run bash image.sh with output captured to image.log and pipefail enabled, then bash package.sh. The patch is applied to scratch files and copied in place to preserve the original labels.

Run verify_local.py beside the exported ZIPs, manifests, CIL, ownership.patch and logs with the original YT5760B-OrangeFox, YT5760B-R32 and YT5760B-R32B-rev5 outputs as siblings. The checked-in manifests identify this build. Fresh builds may produce different hashes.

Future hardware validation should check directory labels and ownership, boot denials, DHCP lease acquisition and renewal, Wi-Fi Direct and wireless Android Auto before and after ACC sleep. No connectivity improvement has been measured yet.
