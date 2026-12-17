# YT5760B LineageOS 17.1 ACC R5

R3 and R4 reached the next kernel 158.57 and 158.58 seconds after the recorded ACC OFF edge, estimated from PC sample times and kernel uptime. On R4 the new kernel started around five seconds before the ACC ON cue. ADB loss occurred close to 150 seconds after OFF. A fixed shutdown deadline is plausible. Neither a hardware watchdog nor an MCU reset was identified by pstore or last_kmsg. Do not equate loss of ADB with deep sleep.

Factory NewkeypadMonitor broadcasts xy.android.acc.off/on. R4 handled the serial frames and touch gate without those broadcasts. R4 sent six bytes after the standby request, consistent with 05 15. UART counters cannot prove MCU receipt. Factory code has a separate conditional sleep status frame but its trigger has not been verified on this board.

HeadunitRevived 4.1.0-beta1-main (2994) calls acquire(600000) on a partial lock in AapService. The app registers both XYAuto actions. SCREEN_OFF has a distinct conditional release path. The ACC OFF branch calls the app's ACC handling code. A release on ACC OFF is not guaranteed. The service can register after the screen has blanked.

R5 sends the existing pair only to the registered org.librehu.headunit receiver for user 0, on validated ignition transitions. A separate worker checks registration for up to 45 seconds. Repeated edges coalesce and a rapid ON cancels an unsent OFF. No extra MCU messages, app termination, lock override or forced suspend. Adapter diagnostics go to the kernel log because this init rejected stdio_to_kmsg. Only the adapter and its inode metadata change. R4 camera support and the running kernel are retained.

Host checks passed for a late receiver, slow registration check, duplicate and rapid edges, corrupt frames, busy serial traffic, standby timing and startup. Both ZIPs pass CRC, shell syntax and system-image round trip checks. Filesystem, executable context and API 29 ARM64 dependencies verified.

Future acceptance requires a real ACC test during the active boot lock, tracking lock release, panel lights and the 150-second point. Require a positive suspend count, nonzero suspend duration, unchanged boot ID, touch and Android Auto reconnection. R5 remains experimental.

R4 control with ACC on showed this lock held at 599.25 seconds and absent at the next sample 5.25 seconds later, with the same process and boot. Its timeout does not match the restart interval.
