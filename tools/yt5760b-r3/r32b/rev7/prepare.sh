set -euo pipefail
base=../r32b-rev6
ln -s ../r31/R31.system.img R31.system.img
cp "$base/meta.json" .
mkdir sys ven original
for part in system vendor;do
 cp --sparse=always "$base/R32.$part.img" .
done
sha256sum -c "$base/R32.sha256"
bash ../review7/verify.sh >checks.log
cp ../review7/{regression.log,scheduler.cil} .
test "$(grep -c expected checks.log)" = 161
test "$(grep -c expected regression.log)" = 220
test ! -s ../review7/permissive
echo 'd3bf5bdea0aad30a07b900689ca1992ae2ef7bea42205e9cd4b0e41f088dd270  ../review7/sched.bin'|sha256sum -c -
cat "$base/candidate.cil" <(echo) scheduler.cil >candidate.cil
