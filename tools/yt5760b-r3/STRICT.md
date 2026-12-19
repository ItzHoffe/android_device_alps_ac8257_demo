# R24 strict policy experiment

Offline analysis only. Do not copy these CIL files onto a unit or turn on enforcement.

Run in a new scratch directory with the four SHA-256 pinned R24 inputs in input/ (plat_sepolicy.cil, 28.0.cil, plat_pub_versioned.cil and vendor_sepolicy.cil). Copy ged-ioctl.cil beside input/. Run python3 /path/to/strict_policy.py /path/to/lineage17/host/bin/secilc. Use the Android 10 host compiler with full diagnostics. Run sepolicy-analyze strict1.bin permissive to inventory inherited exceptions.

The baseline must reproduce 179 violations. The tool narrows overlapping grants, retaining neverallow checks, and removes file ioctl on property targets for the zero-command conflict. report.json records the original and replacement rules. strict1.bin excludes the experimental GED change. ged.bin checks it separately.

This is a proof of compilation across the Android 9 vendor and Android 10 platform policies. Restrictions affect platform services as well as vendor domains. Review removed grants against boot, storage, binder, display, radio, audio and suspend traces before porting them to the owning source policies. Keep versioned mappings intact. Do not carry generated attributes across Android releases.
