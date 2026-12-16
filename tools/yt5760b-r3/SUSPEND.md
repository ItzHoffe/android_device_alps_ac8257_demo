Diagnostic source only. This branch carries the identical MCU transport so it can be built directly from R3.
Test the MCU-only branch first. The separate sleep request uses Android input after a complete ACK write.
No forced /sys/power/state writes, wake-lock deletion or changes to IRQ masks.
The ON frame or a measured system resume queues wake only for sleep requested here.
This cannot itself generate a PMIC interrupt. Confirm UART ownership, ACK delivery, availability of
/system/bin/input and framework authorization on the target before packaging. The recorded
HeadunitRevived::BootAutoStart, GPS and PowerManager blockers must be checked via dumpsys power.
Test with the helper's auto-start disabled before attributing a remaining suspend blocker to the kernel.
Check actual deep-sleep duration, IRQ source, boot ID, display and touch after wake.
