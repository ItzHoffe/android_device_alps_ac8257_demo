set -eu
b=out/host/linux-x86/bin
python3 - "$R" <<'PY'
from pathlib import Path as P
import re,sys
r=P(sys.argv[1])
s=next(l for l in P('../policy/plat_sepolicy.cil').read_text().splitlines() if l.startswith('(typeattributeset system_server_service '))
types=sorted(set(re.findall(r'\b\w+_service\b',s)) - {'system_server_service'})
assert 'thermal_service' in types
(r/'types').write_text('\n'.join(types)+'\n')
print(len(types))
PY
audit(){
 while read -r t; do
 if "$b/sepolicy-analyze" "$1" neverallow -n "neverallow system_server $t:service_manager add;" >$R/probe 2>&1; then echo "$t"; else grep -q 'neverallow violated by allow' $R/probe || { cat $R/probe >&2; exit 1; }; fi
 done < $R/types
}
audit ../r27/final.bin >$R/missing
printf '%s\n' inputflinger_service thermal_service | cmp - "$R/missing"
test "$(wc -l < "$R/types")" = 156
sed 's/^/(allow system_server /;s/$/ (service_manager (add)))/' $R/missing | cmp - "$R/r28.cil"
b=out/host/linux-x86/bin
p=../policy
cat ../r27/vendor_sepolicy.cil <(echo) $R/r28.cil >$R/vendor_sepolicy.cil
$b/secilc -m -M true -G -c 31 -o $R/r28.bin -f /dev/null $p/plat_sepolicy.cil $p/28.0.cil ../r26/combined.cil $R/vendor_sepolicy.cil 2>$R/compile.log || { head -30 $R/compile.log |cut -c1-170; exit 1; }
$b/sepolicy-analyze $R/r28.bin permissive
sha256sum $R/r28.bin
audit $R/r28.bin >$R/remaining
test ! -s $R/remaining
