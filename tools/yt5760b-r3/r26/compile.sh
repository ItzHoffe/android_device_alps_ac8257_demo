set -eu
p=../policy
b=out/host/linux-x86/bin
q=out/target/product/yt5760b/obj/ETC
cp $q/plat_pub_versioned.cil_intermediates/plat_pub_versioned.cil $R/q.cil
cp out/target/product/yt5760b/system/etc/selinux/mapping/29.0.cil $R/29.cil
grep -E '^\((type|typeattribute|typeattributeset|expandtypeattribute|roletype) ' $p/plat_pub_versioned.cil >$R/legacy.cil
python3 - <<'PY'
import os,pathlib
r=pathlib.Path(os.environ['R'])
q=(r/'q.cil').read_text()
a='(allow domain self (process (fork '
assert q.count(a)==1
q=q.replace(a,'''(typeattribute yt26_fork)
(typeattributeset yt26_fork (and (domain) (not (mediacodec))))
(expandtypeattribute (yt26_fork) true)
(allow yt26_fork self (process (fork)))
(allow domain self (process (''')
(r/'combined.cil').write_text((r/'legacy.cil').read_text()+'\n'+(r/'29.cil').read_text()+'\n'+q)
PY
cat $p/vendor_sepolicy.cil <(echo) $p/ged-ioctl.cil <(echo) $R/next.cil > $R/next.vendor.cil
$b/secilc -m -M true -G -c 31 -o $R/next.bin -f /dev/null $p/plat_sepolicy.cil $p/28.0.cil $R/combined.cil $R/next.vendor.cil 2>$R/q.log || { head -16 $R/q.log |cut -c1-150; exit 1; }
$b/sepolicy-analyze $R/next.bin permissive > $R/permissive.txt
test ! -s $R/permissive.txt
sha256sum $R/next.bin
