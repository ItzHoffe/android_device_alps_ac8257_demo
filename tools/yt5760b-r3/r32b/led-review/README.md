# Offline brightness label review against R32B revision 4

Base commit `9cd97c5`. This is a separate policy candidate. The published packages are unchanged.

## Evidence

Saved R27 through R30 kernel logs show both ownership changes in /init.rc lines 744 and 745 failing with Permission denied. In R30, audit events 524 and 525 show init denied setattr on two distinct brightness inodes labeled sysfs in enforcing mode. Revision 4 retains these commands. The existing leds-mt65xx path does not cover leds-ac8x. The class links point to physical nodes elsewhere in sysfs.

The V7 panel R2 settled-wake-dmesg log records the LCD path. The EINT 144 key-off-bezel-check capture records the button LED directory. The AC8257 kernel driver names both LEDs. These are historical observations, pending a live revision 4 path check.

## Candidate and results

Append led.cil to vendor policy for a test compile only. The binary policy comparison found exactly two added genfscon entries and no changed allow rules. The two brightness paths resolve to sysfs_leds. The sibling trigger, max_brightness, power/control and an unrelated LED remain unchanged in the prefix checks.

- Base policy SHA-256 `f4718e517686519c8461b5ad281c93bd92fc25144134496ee34a1e566a58bd7a`
- Candidate SHA-256 `4dd3d12a102cad72768054dde43df585ecefc69b5e38fb3c4d7369dd826bbc3c`
- 137 focused and 220 regression checks passed. No permissive domains. All 119 historical type-based verdicts are unchanged because the change affects path labeling.
- For these nodes init gains open, write and setattr under the existing LED type. Generic sysfs setattr remains denied. Vendor init retains setattr and the light HAL retains read and write. The ACC helper, system_server and untrusted_app still lack direct write access. Other consumers are subject to existing sysfs_leds permissions.
- The light HAL already had access to generic sysfs. The evidence supports correcting boot ownership failures, not a claim about visible brightness or sleep behavior.

Run `POLICY_BIN=/root/yt5760b-orangefox/upper/out-fox/host/linux-x86/bin bash verify.sh` in the Ryzen WSL review5 staging directory with the revision 4 image, prior audit directories and platform inputs in their original sibling locations. Requires debugfs, Python 3 and libsepol.so.2.

## Future on-unit checks

Verify both resolved paths, labels and system ownership after boot. Check for new denials and confirm LCD dimming, bezel illumination and brightness after ACC wake. Keep the conflicting Wi-Fi and DHCP directory ownership requests under review without broadening vendor_init access to userdata.
