# R33 OrangeFox test for YT5760B

Use on R32B revision 9 only. The installer targets system and vendor. Recovery may be original OrangeFox or landscape R2. Run the preflight with system, vendor and userdata unmounted before installing. The R25m rollback requires completed R33 images and restores the older permissive system and vendor. It cannot undo Android userdata changes or recover arbitrary interrupted writes.

The 32-bit OMX process aborted with “gralloc-mapper is missing” during projection. Its SELinux denials concerned renderD128 read/write and card0 mapping. Allow the codec domain to import the two graphics device types without default property access. No change to seccomp or global enforcement.

After ACC OFF the GPS clients were still active and both GPS locks were held. The Bluetooth driver also held a lock. Replace the initial power dump and location-mode shell query with Android 10 Binder checks, keep the parent permit and restrict pause to noninteractive ACC OFF. Retry up to five times over 15 seconds, cancelling on socket hangup. Only quiet idle connectable Bluetooth. Leave connected profiles, discovery, global switches and non-LibreHU GPS clients alone. The helper restores what it changed when the lease ends. The reboot cause remains unconfirmed. This build tests whether reducing wake locks avoids it. No watchdog changes or forced suspend.

On Ryzen use a fresh r33 staging directory beside r32b-rev9. Mount the Android build tree read-only at tree. Copy the revision 9 R32.*.img files and meta.json, create empty sys, ven and original directories, copy these sources alongside ../AccGps.java and ../r32/GpsCheck.java into staging. Provide SIGNING_KEY locally. Run bash build.sh then python3 checks.py. The staging names retain the earlier R32 prefix internally. OrangeFox.sig signs the hash manifest.

Hardware checks pending. Verify projection video with no new codec aborts, actual GNSS fix, release of both GPS locks, Bluetooth reconnection, successful kernel suspend and unchanged boot UUID through 158 seconds OFF. Test quick ON cancellation separately.
