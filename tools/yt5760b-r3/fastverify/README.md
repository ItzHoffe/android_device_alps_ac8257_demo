# Fast verification for YT5760B OrangeFox R2

For the next recovery installation use the read-only helper and accelerate.py on the PC after validating the signed package manifest and verifying the source ranges. The ZIP is unchanged. Normal installation remains available if the helper is unavailable.

The legacy installer copies 242 ranges to tmpfs and reopens each file for hashing. The helper uses BoringSSL from the verified OrangeFox R2 image and hashes directly from a read-only file descriptor. It rejects short ranges. No writes or mount operations are implemented in the helper. The installer retains full SHA-256, preimage and target checks, per-write readback, mount, partition size and recovery guards.

Build with the Android NDK r28c Linux toolchain bin directory in NDK_BIN and R2's /system/lib64/libcrypto.so beside build.sh. The library stays outside Git. The helper digest must match the pinned build in accelerate.py. Test on Ryzen with python3 test.py in the fastverify staging folder beside r33 and r34. The original signed inputs, logs and images stay outside Git.

For ADB recovery sessions, stage the verified helper as /tmp/foxhash34 (0700) in RAM. Verify the recovery and helper hashes with the standard tool before running any code. Generate a new temporary launcher using python accelerate.py checked-input.sh fast.sh and compare its hash after transfer. Use only a trusted current input script with validated source and target ranges. Run the launcher with a regular file for descriptor 3 in RAM. The original ZIP supplies the payloads. Normal GUI installation continues to use the original verifier.

Tests covered all 484 baseline and target image ranges on Ryzen, shell syntax for preflight, install and rollback, and the 83 MB installation ZIP on R2. The full accelerated installation has not been used on hardware.
