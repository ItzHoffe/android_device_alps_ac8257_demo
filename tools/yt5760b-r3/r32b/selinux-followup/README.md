# R32B offline SELinux follow-up

These changes are included in [R32B revision 2](../rev2/README.md). The notes below describe their initial offline evaluation.

Local candidates only. The signed R32B ZIPs do not include these changes. No new on-unit data was collected.

## ACC logging

R31 denied yt5760b_acc write on kmsg_device. The R32B executable still attempts to open /dev/kmsg. The new helper uses Android liblog directly and leaves child stderr alone. Host tests use stderr. The R32B policy already allows logdw_socket write, logd sendto and creation, connection and writing of a datagram socket. Kernel-log writes remain denied.

The ARM64 helper built twice with identical SHA-256 628a34df56dd7476918ae7da0549a68e15cc6fdfab931d4f824d82d895256050 using the verified R32B system image. The binary imports __android_log_print and has no /dev/kmsg path. The full host run-tests.sh suite passed, including 6,944 corruption cases, rapid ACC reversal, continuous UART and GPS worker timeouts. Host tests cannot prove log delivery or wake timing on this unit.

Use build-arm64.sh in an isolated copy with R32B set to the system image path, BIONIC_LIBC set to the Bionic libc source directory, ANDROID_LOG_INCLUDE set to the liblog include directory and LLD optionally set to an explicit linker path.

## Thermal read candidate

R30 reported a merged_hal_service read denial on mtk_thermal_config_prop. The process serves power and thermal HALs. libpowerhal.so references vendor.thermal.manager.data.perf. The vendor property context maps the vendor.thermal.manager.data prefix to this type. The rule covers that type in the shared HAL process, so it is broader than a single property. No property writes, socket writes or generic vendor data permissions were added. Hardware benefit remains unverified.

Run check.sh in its own sibling directory of r32 and r32b with POLICY_BIN set to the host tool directory and a copy of r32/selinux/access.tsv in the working directory. The original r32/audit regression inputs must be present. The compiled candidate passed neverallow compilation, zero permissive domains, the 220 original assertions with historical controls and 27 additional assertions. SHA-256 06f3fda4221be5c60e67a4a5412d066040d1da7901e3f0f803ee9d9cee906abc.

Among 119 historical operation tuples the number denied by base rules went from 90 to 89. Only the thermal read flipped. The ACC fix removes the attempted access while keeping its denial. Extended ioctl restrictions and object labels still matter.

## Deferred

R30 logged thermal_manager denied read/write on .settings labeled vendor_data_file. Two vendor libraries reference /data/vendor/.tp/.settings and init creates its parent. The historical denial contains only a basename. The existing thermal_manager_data_file type would grant access to multiple other processes, including write access for camera, audio and codec components. Verify live path, owner, contexts and consumers before any relabel. No changes were made to thermal settings, thresholds, or userdata.

Future checks should compare AVCs and Android logs on the same boot, verify the ACC messages under yt5760b-acc and measure sleep and wake. Test these two changes separately.
