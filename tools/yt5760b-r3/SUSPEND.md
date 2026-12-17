# ARM64 ACC standby R2

This diagnostic replaces /system/bin/yt5760b_acc in the exact LineageOS R3 system.
It retains the existing init service and policy, V7 Power kernel, Goodix gate and EINT 144 guard.
Build in a private scratch directory containing the C sources and headers.
Set R3 to the raw baseline system path and BIONIC_LIBC to the local Android bionic/libc
directory, then run bash build-arm64.sh using Clang and LLD 16. The output is an API 29 PIE.

## Runtime boundaries

The target is the existing permissive R3 test build only. No enforcement settings change.
If boot completion, executable access, permissive status or UART write access cannot
be confirmed, the adapter withholds acknowledgement and sleep. A read-only reopen
keeps the original touch path available if read/write opening fails.
No broad serial policy grant is packaged. Do not deploy on enforcing builds.

A valid 12 03 OFF must precede 05 10. Only then can one 05 15 reply be sent.
An ON frame cancels a queued sleep. The Android worker gets a 40 ms post-TX
grace period and dispatches KEYCODE_SLEEP through /system/bin/input. The ON
event or a detected system resume requests KEYCODE_WAKEUP for that sleep.
No writes to /sys/power/state, no forced wakelock release and no PMIC programming.
This cannot create an electrical wake interrupt. The board may still require
bezel Power if the MCU does not signal the PMIC.

## Busy UART

R1 depended on a quiet poll interval. Under unrelated 4 ms MCU traffic it missed
the standby deadline. R2 counts from the request and from the actual ACK write.
A due task still checks for a queued ON before transmitting or dispatching sleep.
Run python3 test-busy.py alongside test-serial.py and test-wake.py. The readiness
test exercises the Android code path with a mock boot property and enforcement file.
It checks both blocked cases and expects a single ACK followed by sleep and wake
when ready. This is a host test, not proof of traffic on the physical UART.

## Offline evidence

- Host GCC parser and pseudo-terminal tests passed, including bad checksum, duplicate
  requests, fast cancellation, blocked framework, short TX and simulated resume.
- All 30 versioned ARM64 imports resolve in the saved Android 10 runtime libc.
  The installed ARM64 executable started and held the UART read/write.
- Verified input script, input.jar, app_process64, linker64 and root init service.
- Both archives passed integrity and shell syntax checks. Replaying all four
  changed MiB ranges on a scratch file reproduced the expected test and original
  full-image hashes. Both images passed e2fsck -fn.
- Original executable ownership, 0755 mode and yt5760b_acc_exec label preserved.

## Before on-unit testing

Require exact system, boot, recovery, vendor and vbmeta hashes. Both packages
refuse mounted system or data and unrecognized preimages. A partial write or
ext4 metadata drift can invalidate a reverse delta. Keep a full backup available.
Check sole UART ownership. Confirm actual MCU traffic, Android input authorization,
wake blockers, suspend counters, PMIC interrupt, unchanged boot ID, display and
touch. A host simulation cannot establish any of these hardware results.

## First R2 ignition test

Stock TWRP installed the system-only delta with userdata unmounted. The system
readback, boot and vbmeta checks passed. The vendor partition digest had changed
since R3 staging. A fresh readback passed ext4 checks and the twelve saved vendor
file checks plus init.project.rc. Both ZIPs were pinned to that readback with
unchanged payloads. Normal Android and recovery activity was allowed.

The display darkened on key-off but all five bezel lights stayed on. The launcher
returned on key-on with the same boot ID. Android remained Awake with the display
suspend blocker held. Kernel suspend success and failure counters both stayed at
zero and the last suspend duration was zero. This did not exercise deep resume.

The adapter was the sole observed owner of ttyS2. Its UART reported zero RX and TX
bytes throughout the observation. No standby reply was observed. The PMIC IRQ
also fired periodically during normal operation, so a count change alone cannot
establish an ignition wake. NETWORK_STATS_POLL held an outstanding alarm wake
lock, a separate possible blocker. The LED brightness request read zero even with
the buttons visibly lit.

Next compare stock UART setup, actual RX delivery and MCU initialization before
changing the handshake or interrupt masks. Check the alarm separately. Do not
force suspend to count this as an ignition success.
