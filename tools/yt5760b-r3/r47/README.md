# R47 ACC wake test for LineageOS 17.1

OrangeFox R2, matching R46 system and vendor required. Both ZIPs write only changed system ranges. The reverse ZIP restores R46 from known R46/R47 ranges. Keep it alongside the test ZIP. A mismatched baseline must be investigated before installation. No installation was performed during preparation.

The MT6357 keypad emitted a Power press lasting about eight seconds on the recorded R46 resume. Map scan 116 on that specific keypad to WAKEUP and retain both volume keys. The external Goodix layout keeps POWER. Raw Linux key monitoring remains unchanged.

The ACC service drops its Linux capability set. Its input, GPS and projection Java children select a private libandroid_runtime built from the matching Android 10 tree with JIT and JIT profile saving disabled. The system runtime and SELinux policy are unchanged. Verify the capability bounding set, runtime loading, audit logs, GPS recovery and wireless projection on the unit.

For the private library, use the matching 17.1 Soong intermediates and ninja -t commands for the unstripped arm64 libandroid_runtime.so target. Save the output in cmds in a private build directory and run build-runtime.py with that directory as its argument from the Android tree root. Install the resulting libandroid_runtime.so under /system/lib64/yt5760b_acc/ with normal system library permissions and labels. Install the rc and kl in /system/etc/init and /system/usr/keylayout, and rebuild /system/bin/yt5760b_acc from the adjacent sources.

R46 resumed once on the same boot with automatic wireless projection. A further reported restart with USB and projection connected was outside the capture. The cause remains open. Record multiple consecutive ACC cycles with the same boot ID, increasing suspend count, no ActionsDialog, working touch and automatic projection before treating wake as reliable.
