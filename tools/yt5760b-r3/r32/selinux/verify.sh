set -eu
q=$R/audit
mkdir -p "$q"
set -eu
b=out/host/linux-x86/bin
p=../policy
q=$R/audit
cat "$R/vendor_sepolicy.cil" <(echo) "$q/candidate.cil" >"$q/vendor_sepolicy.cil"
$b/secilc -m -M true -G -c 31 -o "$q/candidate.bin" -f /dev/null $p/plat_sepolicy.cil $p/28.0.cil ../r26/combined.cil "$q/vendor_sepolicy.cil" 2>"$q/compile.log" || { head -24 "$q/compile.log" |cut -c1-160; exit 1; }
$b/sepolicy-analyze "$q/candidate.bin" permissive >"$q/permissive"
test ! -s "$q/permissive"
sha256sum "$q/candidate.bin"
( export R="$q"
 sed 's@\$R/r32.bin@$R/candidate.bin@g' "$q/../regression.sh" >"$q/check.sh"
 . "$q/check.sh"
 for policy in "$q/../final.bin" "$q/candidate.bin"; do
  want=allow
  if [ "$policy" = "$q/../final.bin" ]; then want=deny; fi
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
) > "$q/checks.log"
awk '/expected/ && $1 != substr($NF,1,length($NF)-1){print;exit 1}' "$q/checks.log"
grep -c expected "$q/checks.log"
