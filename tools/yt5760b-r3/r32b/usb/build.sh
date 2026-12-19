#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
for r in R32; do
  sum=29a8038eefc3e0d4ad7b3628e7b42da5e28d4c50937ea3d2721f8ea1d5ea9bc3
  vsum=b392496a427caff6ba7475149363cb5dca16390b8bc25dc147a8805dc316b373
 mkdir "$r"
 cd "$r"
 ln -s ../../r32/$r.system.img base.img
 ln -s ../../${r,,}/$r.vendor.img vendor.img
 echo "$sum  base.img" | sha256sum -c -
 echo "$vsum  vendor.img" | sha256sum -c -
 cp --sparse=always base.img host.img
 mkdir original patched vendor
 trap 'for f in patched original vendor; do if mountpoint -q "$f";then umount "$f";fi;done' EXIT
 mount -o loop,ro,noload,nodev,nosuid,noexec base.img original
 mount -o loop,ro,noload,nodev,nosuid,noexec vendor.img vendor
 mount -t ext4 -o loop,rw,noatime,nodiscard,nodev,nosuid,noexec host.img patched
 python3 ../host.py
 umount patched
 e2fsck -fn host.img >fsck.log
 mount -o loop,ro,noload,nodev,nosuid,noexec host.img patched
 python3 ../host.py verify
 umount patched original vendor
 trap - EXIT
 sha256sum base.img host.img vendor.img >images.sha256
 cd ..
done
