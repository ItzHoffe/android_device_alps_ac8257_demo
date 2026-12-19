# YT5760B LineageOS 17.1 integration

Use the [R23B staging guide](sleep/README.md) for the tested Vulkan, audio and sleep changes.
The [R13 instructions](R13.md) describe an earlier baseline.
The R3 hashes and isolated experiments below describe the historical inputs.

## R3 integration snapshot

These are the local staging sources, not a standalone ROM distribution.
Use a private copy under outputs/YT5760B-LineageOS-17.1/ddk111-egl-test.
Preserve the relative input directories used by each script. Never run on live partitions.
Start with the traced V7 system, prepare the DDK overlay and sync shims, apply the
bezel layout and ACC adapter, then EGL R2 and startup R3. Use the existing protected
userdata mount stages and vendor inputs. Firmware, compiled programs, proprietary
libraries, signing materials and individual unit backups are external inputs.
The bezel preparation script is historical and must not be reapplied to kernel
a4afb24bae on yt5760b-4.19.325-ddk111-bezel-wake-test.

Reference SHA-256 values for independent experiments

- R3 system 3706ff815db1df052181ce966dcee3ce6c6df1ec094cb45f48cf6263092981af
- Bezel Power boot 0bd8eef29e99595a4a97839fa1f812f1197817e2e12d4a80fb9bb739f3114535
- ACC executable b6269a9aeef781f583b3223d7ccce84141cc4cb264573e2eda2289236e8b315a

Run each experiment against the original R3 system. Restore before switching tests.
