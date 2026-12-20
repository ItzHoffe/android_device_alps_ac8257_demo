set -euo pipefail
export PATH="$PWD/source/out/host/linux-x86/bin:$PATH"
cmp ven/etc/selinux/vendor_sepolicy.cil ../r40sleep/vendor.cil
cmp ven/etc/selinux/precompiled_sepolicy ../r40sleep/policy.bin
cat ../r40sleep/vendor.cil <(echo) r44.cil >vendor.cil
secilc -m -M true -G -c 31 -o policy.bin -f /dev/null ../policy/{plat_sepolicy,28.0}.cil ../r26/combined.cil vendor.cil
sepolicy-analyze policy.bin permissive >permissive
test ! -s permissive
python3 checks44.py
