#!/bin/bash
#
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Test the ROM's system step without a recovery, a device or a real system.img.
# Run from any directory with bash tools/ci/test_system_zip.sh.
set -eu
UB=$(dirname "$(realpath "$0")")/../flashable/update-binary.sh
T=$(mktemp -d)
T=$(realpath "$T")
trap 'rm -rf "$T"' EXIT
cd "$T"
fail() { echo "FAIL $1" >&2; cat out >&2; exit 1; }
: > out

# Run only the system section, including its pre-write check and readback.
sed -n '/^SYS=$(part system)$/,/^ui_print "system written and checked /p' "$UB" > step.sh
[ "$(grep -c '^SYS=$(part system)$' step.sh)" = 1 ] &&
	tail -1 step.sh | grep -q '^ui_print "system written and checked ' ||
	fail "cannot isolate the system step in update-binary.sh"

# No device tools on PATH. Record attempts in a file since dd runs in a pipeline.
mkdir bin info
for tool in awk cat cut head sha256sum stat unzip wc; do
	ln -s "$(command -v "$tool")" "bin/$tool"
done
cat > run.sh <<'SH'
TMPD=.
ZIPFILE=$1
REAL_DD=$2
PATH=$PWD/bin
part() { [ "$1" = system ] && echo target; }
ui_print() { echo "$1"; }
abort() { echo "ERROR: $1"; exit 1; }
umount() { echo umount >> attempts; }
sync() { :; }
blockdev() {
	case "$1" in
		--getsize64) stat -c %s target ;;
		*) echo "blockdev $1" >> attempts ;;
	esac
}
dd() {
	echo dd >> attempts
	[ "$1" = of=target ] && [ -f target ] && [ ! -L target ] || return 1
	shift
	for arg do
		case "$arg" in bs=*|seek=*|conv=*) ;; *) return 1 ;; esac
	done
	"$REAL_DD" of=target "$@"
}
. ./step.sh
SH

# Same format as make_flashable_zip.py, with a short final chunk.
printf 'new system' > system.img.000
truncate -s 1M system.img.000
printf 'last chunk' > system.img.001
cat system.img.000 system.img.001 > expected
printf 'installed system' > original
truncate -r expected original
stat -c %s expected > info/system.size
echo 1 > info/system.chunk_mib
echo 'system.img.000 system.img.001' > info/system.chunks
sha256sum expected | cut -d' ' -f1 > info/system.sha256
zip -q -X good.zip info/* system.img.*
# Keep the size and reference hash. Repacking gives the changed data a valid ZIP CRC.
printf 'last chunK' > system.img.001
zip -q -X bad.zip info/* system.img.*
unzip -tq bad.zip > out || fail "invalid test archive"

prepare() {
	cp original target
	: > attempts
	unzip -oq "$1" 'info/*'
}
prepare good.zip
sh run.sh good.zip "$(command -v dd)" > out 2>&1 || fail "valid system refused"
grep -q '^system written and checked ' out || fail "system readback did not finish"
grep -qx dd attempts && cmp -s target expected || fail "wrong system contents"
echo "OK   valid system written and checked"

prepare bad.zip
if sh run.sh bad.zip "$(command -v dd)" > out 2>&1; then fail "damaged system accepted"; fi
grep -q '^ERROR: system damaged in the zip:' out || fail "unexpected failure"
[ ! -s attempts ] || fail "attempted to unmount or write before rejection"
cmp -s target original || fail "installed system changed"
echo "OK   damaged final chunk refused before any write"
