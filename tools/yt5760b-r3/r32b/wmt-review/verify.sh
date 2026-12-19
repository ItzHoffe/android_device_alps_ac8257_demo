#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R=$PWD
export PATH="${POLICY_BIN:?Set the host SELinux tool directory}:$PATH"
img=../r32b-rev3/R32.vendor.img
echo "e0c150cf71609478c40fd77e684df3d52cff225c0e3733a4ba71b619d17c3637  $img" | sha256sum -c -
debugfs -R 'cat /etc/selinux/precompiled_sepolicy' "$img" >base.bin
debugfs -R 'cat /etc/selinux/vendor_sepolicy.cil' "$img" >base.cil
cmp base.cil ../review3/vendor-test.cil
cmp base.bin ../review3/audio.bin
debugfs -R 'cat /etc/init/init.wmt_drv.rc' "$img" >wmt.rc
grep -F 'wait /dev/wmtdetect 5' wmt.rc
debugfs -R 'cat /etc/selinux/vendor_file_contexts' "$img" >vendor.labels
grep '^/dev/wmtdetect.*wmtdetect_device:s0' vendor.labels
debugfs -R 'cat /lib/hw/audio.primary.ac8257.so' "$img" | strings >audio-strings.txt
grep -Fx '/sys/class/BOOT/BOOT/boot/boot_mode' audio-strings.txt
test "$(grep -c '^[(]genfscon .*sysfs_boot_mode ' base.cil)" = 1
grep -F '(genfscon sysfs /devices/virtual/BOOT/BOOT/boot/boot_mode ' base.cil
cp ../r32-review2/access.tsv .
p=../policy
cat base.cil <(echo) wmt.cil >vendor-test.cil
secilc -m -M true -G -c 31 -o wmt.bin -f /dev/null "$p/plat_sepolicy.cil" "$p/28.0.cil" ../r26/combined.cil vendor-test.cil
sepolicy-analyze wmt.bin permissive >permissive
test ! -s permissive
check(){
 if sepolicy-analyze "$policy" neverallow -n "neverallow $2 $3:$4 $5;" >avtest 2>&1;then result=deny
 elif grep -q 'neverallow violated by allow' avtest;then result=allow
 else cat avtest;exit 1;fi
 echo "$result $2 $3:$4 $5 (expected $1)"
 test "$1" = "$result"
}

for policy in base.bin wmt.bin;do
 want=deny
 if [[ "$policy" == wmt.bin ]];then want=allow;fi
 check "$want" vendor_init wmtdetect_device chr_file getattr
 for op in open read write ioctl;do check deny vendor_init wmtdetect_device chr_file "$op";done
 for op in open read;do check allow mtk_hal_audio sysfs_boot_mode file "$op";done
 for op in getattr write append setattr;do check deny mtk_hal_audio sysfs_boot_mode file "$op";done
 check deny mtk_hal_audio audioserver fifo_file write
 check deny mtk_hal_audio default_prop file read
 check deny mtk_hal_audio persist_aee_prop file read
 check allow untrusted_app system_server fd use
 check allow untrusted_app usb_service service_manager find
 check deny untrusted_app usb_device chr_file open
 for op in read write ioctl getattr;do check allow untrusted_app usb_device chr_file "$op";done
 for op in read write ioctl open;do check allow system_server usb_device chr_file "$op";done
 for op in search open read;do check allow system_server usb_device dir "$op";done
 for domain in mnld mtk_agpsd;do
  for op in create unlink write getattr;do check allow "$domain" agpsd_data_file sock_file "$op";done
  check allow "$domain" agpsd_data_file dir add_name
  check deny "$domain" system_data_file sock_file write
 done
 check allow mnld mtk_agpsd unix_dgram_socket sendto
 check allow mtk_agpsd mnld unix_dgram_socket sendto
done
for policy in ../r32b/candidate.bin wmt.bin; do
 want=deny
 if [[ "$policy" == wmt.bin ]];then want=allow;fi
 check "$want" merged_hal_service mtk_thermal_config_prop file read
 check deny merged_hal_service mtk_thermal_config_prop property_service set
 check deny merged_hal_service mtk_thermal_config_prop file write
 check deny merged_hal_service property_socket sock_file write
 check deny thermal_manager vendor_data_file file write
 check deny thermal_manager vendor_data_file file read
 check deny yt5760b_acc kmsg_device chr_file write
 check allow yt5760b_acc logdw_socket sock_file write
 check allow yt5760b_acc logd unix_dgram_socket sendto
 for op in create write connect;do check allow yt5760b_acc yt5760b_acc unix_dgram_socket "$op";done
done
for op in map open getattr;do check allow merged_hal_service mtk_thermal_config_prop file "$op";done
# Preserve older policy controls including the paired R28/R32 bpfloader checks.
sed -e '2d' -e 's@\$R/candidate.bin@$R/wmt.bin@g' ../r32/audit/check.sh >regression.sh
sed 's@^b=.*@b=sepolicy-analyze@' ../r32/audit/basechecks.sh >basechecks.sh
(
 . ./regression.sh
 for policy in ../r32/final.bin "$R/wmt.bin"; do
  want=allow
  if [ "$policy" = ../r32/final.bin ]; then want=deny; fi
  expect "$want" bootanim gpu_device dir search
  expect "$want" camhal3lite gpu_device chr_file map
  expect "$want" mtk_hal_camera atc_backcar_prop file map
  expect deny bootanim gpu_device dir write
  expect deny camhal3lite gpu_device chr_file setattr
  expect deny yt5760b_acc kmsg_device chr_file write
  expect deny mediacodec default_prop file read
  expect deny vendor_init system_data_file dir setattr
  expect deny mnld system_data_file sock_file write
  expect deny mtk_agpsd system_data_file sock_file write
  expect allow mnld agpsd_data_file sock_file write
  expect allow mtk_agpsd agpsd_data_file sock_file write
 done
) >regression.log
cmp ../r32/audit/checks.log regression.log
grep -c expected regression.log
sha256sum wmt.bin
for policy in base.bin wmt.bin;do
 { read -r header
 while read -r src tgt cls op folder prev;do
   if sepolicy-analyze "$policy" neverallow -n "neverallow $src $tgt:$cls $op;" >avtest 2>&1;then verdict=deny
   elif grep -q 'neverallow violated by allow' avtest;then verdict=allow
   else cat avtest >&2;exit 1;fi
   printf '%s\t%s\t%s\t%s\t%s\n' "$src" "$tgt" "$cls" "$op" "$verdict"
 done; } <access.tsv >"$(basename "$policy").tsv"
done

cmp base.bin.tsv ../review3/audio.bin.tsv
awk 'NR==FNR{a[FNR]=$0;next} $0!=a[FNR]{print a[FNR],$0;diff++;if ($1!="vendor_init" || $2!="wmtdetect_device" || $3!="chr_file" || $4!="getattr" || $5!="allow")exit 1} END{if(diff!=1 || FNR!=119)exit 1}' base.bin.tsv wmt.bin.tsv
