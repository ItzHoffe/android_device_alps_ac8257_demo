# R23 ACC sleep test

This is a system-only experiment for the YT5760B running the R21 I²S kernel
and the R22 system. It has passed offline tests only. The device branch at
R13 does not itself produce that baseline. Supply an existing R22 image.
No firmware, personal settings or signing credentials are included.

## What changes

The ACC adapter starts a bounded worker 2, 10 and 26 seconds after a
standby acknowledgement if the CPU is still running. A real ACC ON, a
resume or UART loss cancels its process group. The worker takes no wake lock.

* HeadunitRevived can register after the screen has gone dark. In the
  examined receiver build, SCREEN_OFF releases the ten-minute boot lock
  when LibreHU Service is installed. The worker checks for Android sleep
  and a matching package UID and partial lock before retrying SCREEN_OFF
  for registered receivers in that package only. It never force-stops the app.
* Bluetooth RX interrupted suspend in the captured kernel trace. The trace
  did not identify the HCI packet type. The worker cancels an active
  classic inquiry only while asleep with the adapter on and disconnected.
  Other incoming traffic may still prevent sleep. No driver timeout or
  Bluetooth enable setting changes.
* The R22 media source here documents the existing volume and mute bridge.
  R23 preserves the installed R22 media files byte for byte.

## Offline build

Use a disposable build directory. Copy the parent directory's C source,
headers and build-arm64.sh there. Follow its BIONIC_LIBC and R3 requirements
to build yt5760b_acc. Run bash /path/to/sleep/build-java.sh with R8_JAR set.
Run the parent run-tests.sh with Bash on Linux for mock serial tests.
Run stage.py from the build directory with a raw R22 image as argument.
It creates a separate r23.img with debugfs and checks it with e2fsck.
The original system image must remain available for rollback. Rebuilt
filesystem timestamps can differ from the locally packaged test image.

## On-unit checks still needed

Keep Bluetooth and HeadunitRevived enabled. Record the boot ID, suspend
success counter, dumpsys power and YT-R23 logcat entries before and after
an ignition cycle exceeding 158 seconds. Verify lock release, an actual
deep suspend, same-boot wake, audio, touch and Android Auto reconnection.
If bt_drv events continue when discovery is false, capture HCI event
types before making further changes to radio power management.
