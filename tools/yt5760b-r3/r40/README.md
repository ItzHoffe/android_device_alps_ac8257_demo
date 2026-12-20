# R40 candidate from R39 volume

The receiver helper runs once at boot for up to six minutes without taking a wake lock. It observes a foreground OpenHeadunit main screen and a formed Wi-Fi Direct group. After group loss it checks for disabled P2P, enabled Wi-Fi, disconnected Bluetooth, the same foreground screen, the expected UID and an awake device before one app restart. This is a recovery experiment. A deliberate cancellation can look like a timeout, and the foreground check and restart are separate operations. Test on hardware with SELinux enforcing. Verify first connection, normal cancellation, active projection, ACC OFF and hardware decoding. No scan or decoder changes.

Remove the unused gps_mnl directory creation from both init copies. Existing files are left in place. Keep the vendor GPS path and 63-step gain table.

Use the R39v staging layout with R39.sha256, copies of the input images, R39v stock-gains.txt, Check.java, R22Audio.java, checks scripts and existing packaging tooling. Run python3 stage.py then bash build.sh with the private signing path supplied by the build account. Verify the app UID and run the partition preflight before installation. Rollback from R40 requires restoring R21 boot before the R25m system/vendor rollback in the same OrangeFox R2 session. R25m is permissive.

The standalone WPA3 build is excluded. Mount the R39 system read-only at sy39 for wifi-check.py. Even with the 1.2 interface and both keystore helpers, the ELF check finds missing sk_pop_free_ex and two HIDL symbols on VNDK 28. A compatible backport and Wi-Fi Direct testing are needed before replacing the vendor service.

