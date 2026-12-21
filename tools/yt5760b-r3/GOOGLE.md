Optional system integration only. R3 runs SDK 29 ARM64 with ARM32 support.
Use a licensed standalone Android 10 package set with product priv-app and etc/permissions
in the same partition. Provide a trusted list of package names and SHA-256 signer digests
separate from the bundle. Run python3 audit-google.py PRODUCT_ROOT TRUSTED_LIST.
Require existing package signature and upgrade compatibility before staging anything.
No APKs, auto-enabling, grants through adb, or data migrations are included.