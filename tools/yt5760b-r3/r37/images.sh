set -euo pipefail
python3 generate.py
bash policy.sh
python3 dexcheck.py >dexcheck.log
python3 test.py |tee test.log
python3 prepare.py
sha256sum -c R36.sha256
for m in ven sys;do if mountpoint -q "$m";then umount "$m";fi;done
sed -n '/^trap /,/^sha256sum R32/p' ../r36/build.sh |sed 's|../r35/|../r36/|g' >mounts.sh
bash -eu mounts.sh
