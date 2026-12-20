set -euo pipefail
export PATH="$PWD/tree/out/host/linux-x86/bin:$PATH"
test -n "$SIGNING_KEY"
python3 dexcheck.py >dexcheck.log
cat ../r35/vendor.cil <(echo) r36.cil >vendor.cil
secilc -m -M true -G -c 31 -o policy.bin -f /dev/null ../policy/{plat_sepolicy,28.0}.cil ../r26/combined.cil vendor.cil
sepolicy-analyze policy.bin permissive >permissive
test ! -s permissive
python3 ../r34/checks.py |tee checks.log
python3 checks36.py |tee -a checks.log
python3 test.py |tee test.log
python3 prepare.py
sha256sum -c ../r35/R32.sha256
trap 'for m in original ven sys;do if mountpoint -q "$m";then umount "$m";fi;done' EXIT
for pair in 'system sys' 'vendor ven';do
 set -- $pair
 img=R32.$1.img
 mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec "$img" "$2"
 python3 verify.py "$2" patch
 umount "$2"
 e2fsck -fn "$img" >fsck.$1.log
 mount -o loop,ro,noload,nodev,nosuid,noexec ../r35/"$img" original
 mount -o loop,ro,noload,nodev,nosuid,noexec "$img" "$2"
 python3 verify.py "$2"
 umount original "$2"
done
sha256sum R32.system.img R32.vendor.img |tee R32.sha256
python3 -u pack.py >pack.log
cmp ../r35/R25m.sha256 R25m.sha256
python3 -u test32.py | tee rehearsal.log
openssl dgst -sha256 -keyform DER -sign "$SIGNING_KEY" -out OrangeFox.sig OrangeFox.sha256
openssl dgst -sha256 -verify ../public.pem -signature OrangeFox.sig OrangeFox.sha256
sha256sum -c OrangeFox.sha256
