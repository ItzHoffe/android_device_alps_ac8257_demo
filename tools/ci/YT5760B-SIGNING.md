# YT5760B release signing

This optional tool is separate from the current XYAuto OrangeFox packaging workflow. The smoke test is pinned to R24. Do not run `init` for the existing YT5760B identity.

The historical R24 framework had the AOSP platform certificate c8a2e9bccf597c2fb6dc66bee293fc13f2fc47ec77bc6b2b0d52c11f51192ab8.
A genuine release needs a full matching target-files package. Do not patch build tags, suppress Trust, replace a single APK or install a re-signed image over existing data without a migration test.

Run tools/ci/yt5760b-sign.sh from the LineageOS 17.1 tree using bash.

- smoke /absolute/new.apk verifies the R24 framework input hash and signs a disposable copy using temporary keys in tmpfs. Verify the printed fingerprint with apksigner verify --print-certs. Never install this sample.
- init /secure/new-directory creates five encrypted role keys interactively. Use only for a new identity. Preserve existing project keys if available. Keep encrypted backups outside the build tree and test recovery before use.
- sign /secure/key-directory input-target_files.zip output-target_files.zip uses the Android 10 host signing tools and maps the five standard roles and OTA certificate. Use a clean build without the CI transition patch that retains test OTA trust. Packaged APEX requires separate review. This command produces target files only.

Before release, verify all R24 integration changes exist in the source build, including the Wi-Fi module. Audit APK signers including presigned packages and vendor shared UIDs, SELinux mac_permissions, OTA and recovery trust, build fingerprints and verified boot metadata. Check the original shared UID and platform signatures against an isolated migration test. A new platform signer can break installed apps and signature permissions. Archive integrity alone is insufficient. Neither a recovery ZIP nor a live key transition is authorized by this workflow.
