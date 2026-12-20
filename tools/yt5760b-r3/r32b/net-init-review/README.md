# Wi-Fi and DHCP ownership review for R32B revision 5

The R27 through R30 dmesg logs each contain six failed commands in this group. No revision 5 boot log is available. The read-only images confirm the same commands and the enforcing policy explains the failures.

## Proposed cleanup

Platform /init.rc lines 501, 502 and 505 already create the directories during post-fs-data. Keep those commands. Remove the following four operations from the active board scripts.

| Script | Operations to remove | Platform result |
|---|---|---|
| /vendor/etc/init/hw/init.connectivity.rc lines 25–26 | Duplicate mkdir for /data/misc/wifi and its sockets directory | 0770 wifi wifi |
| /odm/yt5760b-init.ac8257.rc lines 363–364 | mkdir and chown requesting dhcp wifi for /data/misc/dhcp | 0770 dhcp dhcp |

The active ODM script is imported from /init.rc and stored in the system image. It imports the vendor connectivity script. Keep the inactive vendor copy and factory and meta scripts unchanged. Preserve all /data/vendor/wifi setup and the supplicant service. A future cumulative package would need both system and vendor. No policy change or manual userdata migration is needed for this candidate.

## Checks

From a disposable Ryzen WSL staging directory mount the original revision 5 system and vendor images at sys and ven with ro,noload,nodev,nosuid,noexec. Set POLICY_BIN to the host tools directory. Run python3 review.py with assertions enabled. It pins the three scripts and compiled policy by SHA-256, generates ownership.patch and checks effective post-fs-data commands. Apply the patch with patch -p1 --fuzz=0 only on disposable copies with the same layout.

All 24 permission checks passed. Platform init has search, create, setattr and add_name on wifi_data_file, wpa_socket and dhcp_data_file directories. Vendor init lacks those permissions. No new verifier diagnostics appeared. The vendor connectivity script passed. The ODM script still has four pre-existing syntax errors confirmed in R30, involving recursive chmod, two mknod commands and the meta_tst user directive. Those are init syntax problems, separate from SELinux.

Patch application on copies produced these SHA-256 values.

- ODM 280b6e8da530daa132591bdacb8eabaa4350c4449cbb83acfc43f2df746d30a8
- Connectivity 391809e3207bd12d1c73374ebc0d9bbf83dd42ad6303a8fbee37dd8c12d093d7

## Deferred

The remaining chmod of /data/misc/wifi/p2p_supplicant.conf concerns a file referenced alongside the vendor path by the shipped supplicant. The separate /data/misc/wpa_supplicant directory differs from the platform /data/misc/wifi/wpa_supplicant path. Confirm migration and runtime usage before changing either. Keep wide-dhcpv6 separate. Do not broaden vendor_init access to platform data.

For a future hardware test, compare boot denials, owners and labels, DHCP lease acquisition and renewal, Wi-Fi Direct and wireless Android Auto before and after ACC sleep. This cleanup has no demonstrated connection or performance benefit yet.
