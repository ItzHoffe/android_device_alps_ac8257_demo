#!/bin/bash
# Arguments are extracted system image root, R44 vendor root, new scratch directory.
set -euo pipefail
s=$(realpath "$1")/system
v=$(realpath "$2")/etc/selinux
out=$3
mkdir -m 700 "$out"
p=$s/etc/selinux
test "$(cat "$v/plat_sepolicy_vers.txt")" = 28.0
files=("$p/plat_sepolicy.cil" "$p/mapping/28.0.cil")
for dir in "$p" "$s/system_ext/etc/selinux" "$s/product/etc/selinux"; do
    if [[ $dir != "$p" ]];then
        for part in system_ext product;do
            f=$dir/${part}_sepolicy.cil
            if [[ -f $f ]];then files+=("$f");fi
        done
        if [[ -f $dir/mapping/28.0.cil ]];then files+=("$dir/mapping/28.0.cil");fi
    fi
    if [[ -f $dir/mapping/28.0.compat.cil ]];then files+=("$dir/mapping/28.0.compat.cil");fi
done
cat "$v/vendor_sepolicy.cil" >"$out/vendor_sepolicy.cil"
if ! grep -q '^[(]allow yt5760b_acc mygpio_device ' "$p/plat_sepolicy.cil";then
    printf '\n' >>"$out/vendor_sepolicy.cil"
    cat "$(dirname "$0")/vendor-acc.cil" >>"$out/vendor_sepolicy.cil"
fi
secilc -m -M true -G -c 31 -o "$out/policy" -f /dev/null "${files[@]}" "$v/plat_pub_versioned.cil" "$out/vendor_sepolicy.cil"
sepolicy-analyze "$out/policy" permissive >"$out/permissive"
test ! -s "$out/permissive"
echo 'Policy compiled without permissive domains'
