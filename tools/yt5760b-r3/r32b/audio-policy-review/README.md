# R32B revision 2 offline audio policy review

This candidate is included in [R32B revision 3](../rev3/README.md). The following notes describe its initial offline evaluation.

Local candidate based on 7caf1fa. No recovery package has changed. This does not establish a speaker, Android Auto or sleep fix.

## Evidence

The saved R26 through R30 top-level text logs contain 40, 22, 6, 2 and 1 distinct enforcing audio boot-mode denials respectively, deduplicated by audit timestamp and event ID within each folder. No match was found in the limited R31 and R32 captures. There is no live R32B revision 2 capture.

The actual revision 2 vendor audio library audio.primary.ac8257.so references /sys/class/BOOT/BOOT/boot/boot_mode. The vendor CIL contains a single sysfs mapping for sysfs_boot_mode at /devices/virtual/BOOT/BOOT/boot/boot_mode. The candidate grants only open and read on that file type to mtk_hal_audio. It preserves write, append, setattr and getattr denials. Pipe writes to audioserver, general properties and AEE reporting remain blocked. An earlier pipe denial alone does not establish a routing failure.

## Results

The vendor partition and policy extracted from it matched the revision 2 baseline. The candidate compiled with neverallow checks enabled and no permissive domains. All 220 prior regression checks, 27 thermal and ACC checks and 74 audio, USB and GPS checks passed. Of 119 historical source/target/class/operation combinations, 89 were denied on revision 2 and 88 on the candidate. Only the boot-mode read changed in that sample. Open was tested separately. The remaining count includes intended blocks and historical events.

The USB checks cover system_server enumeration and node access, app service discovery and use of a passed file descriptor. Direct app opens remain blocked. These base checks do not prove specific USB ioctl commands, user consent, phone enumeration or wired projection.

Both mnld and mtk_agpsd have dedicated socket create, write, unlink and getattr permissions and can send datagrams to each other. Generic system_data_file socket writes remain denied. The saved vendor mtk_agpsd.rc restores the directory label for /data/agps_supl without a recursive restore. Parent and existing socket labels need live verification before changing anything. No relabel or userdata change is included.

## Reproduction

In a fresh sibling directory of r32b-rev2 and r32-review2, run verify.sh with POLICY_BIN pointing to the host SELinux tool directory. The private workspace must contain the original r32/audit regression inputs, r26 through r31 policy controls, policy directory and r32-review2 evidence. The script reads only the offline vendor image and writes working files to its own directory. Keep generated binaries and extracted vendor strings outside Git.

Candidate SHA-256 is 53443a40a1fd746915297d843af20ea06e6c76fb3160c79e792ad60e1961f1ac. For a future comparison, capture enforcing AVCs on revision 2 at startup, local playback and resume, then repeat on this candidate if the denial persists.
