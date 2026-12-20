set -euo pipefail
mountpoint -q source || mount -o ro,noload,loop /mnt/d/yt5760b-lineage-build/sources.ext4 source
ln -sfn "$PWD/source" tree
mountpoint -q merged || mount -t overlay overlay -o lowerdir="$PWD/source",upperdir="$PWD/upper",workdir="$PWD/work" merged
cp ../r36/{cmds,base34.py,base35.py,dexcheck.py,framework.sh,meta.json,manifest.inc,checks36.py} .
cp ../r36/patch.py base36.py
cp --sparse=always ../r36/R32.*.img .
bash framework.sh >framework.log 2>&1
python3 dexcheck.py >dexcheck.log
