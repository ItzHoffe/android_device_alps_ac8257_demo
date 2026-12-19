b=out/host/linux-x86/bin
p=../policy
cat ../r26/next.vendor.cil <(echo) $R/r27.cil >$R/vendor_sepolicy.cil
$b/secilc -m -M true -G -c 31 -o $R/r27.bin -f /dev/null $p/plat_sepolicy.cil $p/28.0.cil ../r26/combined.cil $R/vendor_sepolicy.cil 2>$R/compile.log || { head -30 $R/compile.log |cut -c1-170; exit 1; }
$b/sepolicy-analyze $R/r27.bin permissive
sha256sum $R/r27.bin
