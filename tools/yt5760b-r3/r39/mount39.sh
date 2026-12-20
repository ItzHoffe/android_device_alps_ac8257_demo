set -eu
mountpoint -q source || mount -o ro,noload,loop /mnt/d/yt5760b-lineage-build/sources.ext4 source
mountpoint -q sys || mount -o ro,noload,loop R32.system.img sys
mountpoint -q ven || mount -o ro,noload,loop R32.vendor.img ven
