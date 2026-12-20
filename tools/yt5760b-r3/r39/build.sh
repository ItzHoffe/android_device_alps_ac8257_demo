set -euo pipefail
test -n "$SIGNING_KEY"
cmp R38.sha256 ../r38/R32.sha256
sha256sum -c R38.sha256
mountpoint -q source || mount -o ro,noload,loop /mnt/d/yt5760b-lineage-build/sources.ext4 source
trap 'for m in original ven sys source;do if mountpoint -q "$m";then umount "$m";fi;done' EXIT
bash mount39.sh
bash audio.sh
cat ven/etc/selinux/vendor_property_contexts props39 >props
bash policy.sh |tee policy.log
umount sys ven
test ! -s permissive
for pair in 'system sys' 'vendor ven';do
 set -- $pair
 img=R32.$1.img
 mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec "$img" "$2"
 if [ "$2" = ven ];then cmp ven/etc/selinux/precompiled_sepolicy ../r37/policy.bin;fi
 python3 edit.py "$2" patch
 umount "$2"
 e2fsck -fn "$img" >fsck.$1.log
 mount -o loop,ro,noload,nodev,nosuid,noexec ../r38/"$img" original
 mount -o loop,ro,noload,nodev,nosuid,noexec "$img" "$2"
 python3 edit.py "$2"
 if [ "$2" = sys ];then source/out/host/linux-x86/bin/host_init_verifier sys/odm/yt5760b-init.ac8257.rc;fi
 umount original "$2"
done
sha256sum R32.system.img R32.vendor.img |tee R32.sha256
bash package.sh
