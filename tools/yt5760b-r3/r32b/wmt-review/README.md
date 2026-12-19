# R32B revision 3 connectivity startup review

This change is included in [R32B revision 4](../rev4/README.md). The notes below describe its initial offline evaluation.

Local offline candidate for the original revision 3 vendor policy. No package or live device changes.

## Finding

The vendor early boot script init.wmt_drv.rc loads wmt_drv.ko and then waits up to five seconds for /dev/wmtdetect. The vendor file contexts label that character device wmtdetect_device. In saved R30 dmesg the module load succeeded at 30.519 s, an enforcing vendor_init getattr denial on the named node followed at 30.536 s, and the wait expired at 35.528 s. The node already existed at the time of the denial. The revision 3 binary still denies this metadata check.

| Saved dmesg | Enforcing denial before timeout | Wait reported |
| --- | --- | --- |
| R27 | Yes | 5005 ms |
| R28 | Yes | 5004 ms |
| R29 | Yes | 5003 ms |
| R30 | Yes | 5004 ms |

R31 and revision 3 lack comparable on-device evidence here. Actual startup savings depend on driver timing and other startup work. The separate wait for /only_for_timeout in the modem script is outside this change.

## Scope and verification

Allow vendor_init to get metadata for the wmtdetect_device character device type. Preserve the existing setattr permission and the original wait for driver readiness. Opening, reading, writing and issuing ioctls remain denied. No Wi-Fi or Bluetooth driver behavior is changed.

The candidate passed 220 historical controls and 111 focused checks. No permissive domains were present. Of 119 historical operation tuples, 88 were denied at baseline and 87 with this change. The remaining cases include intentional restrictions. The full normalized compiled policy comparison showed only the getattr addition. GPU GED command filtering, audio pipe permissions and GPS labels remain unchanged. No new evidence ties those restrictions to a current malfunction.

Run verify.sh from a fresh staging directory next to the existing private r32b-rev3 and review3 inputs with POLICY_BIN set to the Android host policy tools. Retain the prior regression inputs. Then run python3 compare.py with libsepol.so.2. Generated files stay in the staging directory. Candidate SHA-256 is f4718e517686519c8461b5ad281c93bd92fc25144134496ee34a1e566a58bd7a.

Future hardware validation should confirm enforcing mode, successful WMT load and wait, no repeat denial, working Wi-Fi and Bluetooth, and comparable cold boot timings. Do not remove the wait or use a blanket device permission.
