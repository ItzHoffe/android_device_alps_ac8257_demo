set -euo pipefail
export PATH="$PWD/tree/out/host/linux-x86/bin:$PATH"
cat ../r37/vendor.cil <(echo) r39.cil >vendor.cil
secilc -m -M true -G -c 31 -o policy.bin -f /dev/null ../policy/{plat_sepolicy,28.0}.cil ../r26/combined.cil vendor.cil
sepolicy-analyze policy.bin permissive >permissive
test ! -s permissive
python3 ../r34/checks.py |tee checks.log
python3 checks36.py |tee -a checks.log
python3 checks37.py |tee -a checks.log
python3 checks39.py |tee -a checks.log
