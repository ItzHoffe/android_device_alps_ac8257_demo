# YT5760B R44 hotspot DHCP

R43 on OrangeFox R2 selected ap0, completed automatic channel selection at 2412 MHz and enabled the hotspot. The Pixel completed the RSN handshake but never received a lease. NetworkStack logged repeated DHCP discoveries and a failed ARP update for each offer. The enforcing audit named DhcpServer.ap0 and denied network_stack the net_admin capability.

Android 10 system/sepolicy/private/network_stack.te documents this use of SIOCSARP. Restore the capability to network_stack and add only SIOCSARP (0x8955) to its UDP socket ioctl allowlist. The capability applies to that domain across interfaces. The policy does not grant net_admin to ordinary apps. The Wi-Fi binaries, scanning behavior, WPA3 and projection code stay at R43.

## Rebuild and validation

Use the private R43 staging layout. Start with copies of its R32.system.img and R32.vendor.img and R32.sha256 as R43.sha256. Copy mount39.sh, manifest.inc, meta.json, faster.py, check41.py and R25m.sha256 from r43 and checks36.py from r40sleep. Create empty source, sys, ven and original directories and symlink tree to source. Keep earlier release images and device guards in the same relative locations. Run bash build44.sh with SIGNING_KEY provided outside Git. Run verify_local.py against the signed packages on Windows with the R43 package set and companion boot rollback present.

The policy compiled with zero permissive domains. Capability tests, filesystem checks, VINTF, the two-file vendor audit and the byte-for-byte install and rollback rehearsal passed. The vendor-only installer verifies both partitions. Normal mount activity can change the expected ext4 metadata and requires revalidation before installation.

## Head-unit test

OrangeFox R2 verified the four vendor ranges and both complete images. For this unit the temporary installer used recalculated baseline hashes after verifying that the only differences in the first ranges were ext4 mount and access metadata. System, boot, recovery and vbmeta hashes stayed unchanged.

LineageOS started with SELinux enforcing. The protected hotspot used ap0 on channel 1 (2412 MHz). The Pixel completed the RSN handshake, received an IPv4 lease and appeared as a reachable neighbor. The user confirmed the connection. NetworkStack reported no DHCP errors and the kernel logged no DhcpServer denial during the check. Internet sharing was not tested. WPA3-only internet, scanning and wireless Android Auto were last tested on R42.
