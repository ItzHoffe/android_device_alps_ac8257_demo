# R40 candidate from R39 volume

The receiver helper runs once at boot for up to six minutes without taking a wake lock. It observes a foreground OpenHeadunit main screen and a formed Wi-Fi Direct group. After group loss it checks for disabled P2P, enabled Wi-Fi, disconnected Bluetooth, the same foreground screen, the expected UID and an awake device before one app restart. This is a recovery experiment. A deliberate cancellation can look like a timeout, and the foreground check and restart are separate operations. Test on hardware with SELinux enforcing. Verify first connection, normal cancellation, active projection, ACC OFF and hardware decoding. No scan or decoder changes.

Remove the unused gps_mnl directory creation from both init copies. Existing files are left in place. Keep the vendor GPS path and 63-step gain table.

Use the R39v staging layout with R39.sha256, copies of the input images, R39v stock-gains.txt, Check.java, R22Audio.java, checks scripts and existing packaging tooling. Run python3 stage.py then bash build.sh with the private signing path supplied by the build account. Verify the app UID and run the partition preflight before installation. Rollback from R40 requires restoring R21 boot before the R25m system/vendor rollback in the same OrangeFox R2 session. R25m is permissive.

The standalone WPA3 build is excluded. Mount the R39 system read-only at sy39 for wifi-check.py. Even with the 1.2 interface and both keystore helpers, the ELF check finds missing sk_pop_free_ex and two HIDL symbols on VNDK 28. A compatible backport and Wi-Fi Direct testing are needed before replacing the vendor service.


## ACC sleep revision

Use the R40-sleep output set with install SHA-256 fbb32d665fc2d131c53d77ee0752629cb2d523208d48200a445affa4421b7590. The earlier R40 set has different hashes. Keep each rollback with the matching install. This revision still starts from R39.

R39 reboot history recorded 152 and 153 second intervals. One boot logged four failed suspends, two from WLAN, one from bt_drv and one from alarmtimer returning EBUSY. GPS and receiver AudioMix were active afterward. The reset source is unknown. A completed MCU ACK write does not prove receipt.

The earlier worker could finish its five-second wait between OFF and standby. R40 starts that worker after writing the complete standby ACK, waits up to twelve seconds for noninteractive Android and allows a second attempt after a failed worker. The existing ON, serial disconnect and kernel resume paths cancel the lease. The Bluetooth guard only changes scan mode for a disconnected idle adapter. Registered-only OFF delivery now also covers late single-client AudioMix attributed to the receiver. This gives the app another chance to close projection. No Wi-Fi scan suppression, alarm cancellation, watchdog changes or forced suspend. Independent radio wakeups may still occur.

For staging, put the device tool sources under src, including sleep/R23Quiet.java and sleep/Test.java. Copy the r40 scripts and Java files to the staging root. Run bash src/run-tests.sh and the build steps above. Recheck all 242 ranges and verify the companion boot rollback.

On-unit checks pending. Record boot ID and suspend count, test fast ON, then leave ACC off for at least 180 seconds with Bluetooth, Wi-Fi and Location enabled. Require no preloader reset, same boot ID and increased success count. Check GNSS recovery, Bluetooth discovery, Android Auto, audio and touch. Repeat from a cold start with a late receiver launch. A dark panel or missing USB alone is inconclusive.
