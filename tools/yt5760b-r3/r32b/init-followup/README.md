# Offline startup review against R32B revision 7

Base 14fce85. These are scratch changes for evaluation. No live revision 7 logs were available. Each saved R27 through R30 dmesg contains the same twelve unexported property trigger errors, one ignored bugreport duplicate, six calls to missing VoLTE services and one denied audio directory command. The source commands remain in the revision 7 images.

## Candidate

- In the active ODM script on system, remove twelve rejected property actions. Two target PPPoE, two target MBIM and eight adjust TCP settings for test SIMs. The launchpppoe and mbimd executables are absent. Leave disabled service declarations untouched. Do not export the properties or enable test SIM tuning.
- Drop the ODM post-fs-data request for /data/misc/audio with mode 0777. R30 audit 31 records vendor_init denied setattr on audio_data_file. Revision 7 denies search, create and setattr there, and permits all three for mtk_audiohal_data_file. Keep /data/vendor/audiohal and /data/misc/audioserver. No manual userdata changes, ownership migration or new SELinux rules.
- In lineage-system.rc remove only the ignored bugreport definition. Keep the existing ODM dumpstate command, keycodes 114 115 116, late_start class and disabled oneshot flags.
- In init.volte_imsm_93.rc drop 15 stop/restart commands across five modem states for three undefined services, vendor.volte_stack, vendor.volte_ua and vendor.volte_imcb. Six were attempted per saved startup. Preserve the actual volte_imsm_93 service, its start and stop actions, radio cleanup and one-second wait. The wait logged about 1 second in R30. Its timing role needs separate modem testing before changing it.

## Verification

Run review.py with Python assertions enabled in a disposable directory with revision 7 system and vendor images mounted read-only at sys and ven with noload,nodev,nosuid,noexec. Set POLICY_BIN to the host tool directory. The script pins the input hashes, checks six policy decisions, validates the three source and output scripts separately with host_init_verifier and writes only scratch copies under candidate. Host verification alone does not detect the device-specific property restrictions or duplicate across files. The historical logs and manual comparison of removed commands supply that evidence.

Candidate SHA-256 values

- sys/odm/yt5760b-init.ac8257.rc 7b4eeef1997975916d621fbc8bcc4c6573fede01d919dbfcc6cb1aa0bf31cea1
- sys/system/etc/init/lineage-system.rc 465e59a950b77e864359b0c65bb1121a38248d644eb7f760c3b170862401d4a8
- ven/etc/init/init.volte_imsm_93.rc 5e164fdf1395e3e0e9187198a4ab540b868fe83d6fc88133cc082e4552c3b127

Future verification should cover clean boot logs, bugreport registration, media playback, modem readiness and ACC resume. Test cellular functionality with a SIM before claiming it verified. No speed or connectivity improvement was measured. Keep unrelated property, bootprof and platform-data denials restricted pending functional evidence.
