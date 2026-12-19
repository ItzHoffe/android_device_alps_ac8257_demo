#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R=$PWD
b=${POLICY_BIN:?Set the host SELinux tool directory}
export PATH="$b:$PATH"
echo 'c0c415eb4d12ad31af024e3d0695851069988b058efe078fb24133a6efefd517  ../r32b/candidate.bin' | sha256sum -c -
p=../policy
cat ../r32b/vendor_sepolicy.cil <(echo) thermal-read.cil >vendor-test.cil
secilc -m -M true -G -c 31 -o thermal.bin -f /dev/null "$p/plat_sepolicy.cil" "$p/28.0.cil" ../r26/combined.cil vendor-test.cil
sepolicy-analyze thermal.bin permissive >permissive
test ! -s permissive
check(){
 if sepolicy-analyze "$policy" neverallow -n "neverallow $2 $3:$4 $5;" >avtest 2>&1;then result=deny
 elif grep -q 'neverallow violated by allow' avtest;then result=allow
 else cat avtest;exit 1;fi
 echo "$result $2 $3:$4 $5 (expected $1)"
 test "$1" = "$result"
}
for policy in ../r32b/candidate.bin thermal.bin; do
 want=deny
 if [[ "$policy" == thermal.bin ]];then want=allow;fi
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
sed -e '2d' -e 's@\$R/candidate.bin@$R/thermal.bin@g' ../r32/audit/check.sh >regression.sh
sed 's@^b=.*@b=sepolicy-analyze@' ../r32/audit/basechecks.sh >basechecks.sh
(
 . ./regression.sh
 for policy in ../r32/final.bin "$R/thermal.bin"; do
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
sha256sum thermal.bin
for policy in ../r32b/candidate.bin thermal.bin;do
 { read -r header
 while read -r src tgt cls op folder prev;do
   if sepolicy-analyze "$policy" neverallow -n "neverallow $src $tgt:$cls $op;" >avtest 2>&1;then verdict=deny
   elif grep -q 'neverallow violated by allow' avtest;then verdict=allow
   else cat avtest >&2;exit 1;fi
   printf '%s\t%s\t%s\t%s\t%s\n' "$src" "$tgt" "$cls" "$op" "$verdict"
 done; } <access.tsv >"$(basename "$policy").tsv"
done
awk 'NR==FNR{a[FNR]=$0;next} $0!=a[FNR]{print a[FNR],$0;diff++} END{exit !(diff==1 && FNR==119)}' candidate.bin.tsv thermal.bin.tsv
