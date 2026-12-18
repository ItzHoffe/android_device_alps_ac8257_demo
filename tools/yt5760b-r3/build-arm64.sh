#!/bin/bash
set -eu
: "${BIONIC_LIBC:?Point to bionic/libc}"
: "${R3:?Set the R3 system image path}"
echo "3706ff815db1df052181ce966dcee3ce6c6df1ec094cb45f48cf6263092981af  $R3" | sha256sum -c -
debugfs -R 'dump /system/apex/com.android.runtime.release/lib64/bionic/libc.so libc.so' "$R3"
echo "1391230673eab96170c2a853416652039ae38ef9a25f25f5f5ae047bd96b0aba  libc.so" | sha256sum -c -
b=$BIONIC_LIBC
cc=(clang-16 --target=aarch64-linux-android29 -nostdlib -fPIE -Oz -fstack-protector-strong -isystem "$b/include" -isystem "$b/kernel/uapi/asm-arm64" -isystem "$b/kernel/uapi" -isystem "$b/kernel/android/uapi" -isystem "$b/kernel/android/scsi" -I"$b")
"${cc[@]}" -c "$b/arch-common/bionic/crtbegin.c" -o crt.o
"${cc[@]}" -c "$b/arch-common/bionic/crtend.S" -o end.o
"${cc[@]}" -Wall -Wextra -Werror -c xyauto-acc.c -o adapter.o
"${cc[@]}" -fuse-ld=lld-16 -pie -Wl,-s,-z,now,-z,relro,--no-undefined,--build-id=sha1 crt.o adapter.o libc.so end.o -o yt5760b_acc
readelf -d yt5760b_acc | grep NEEDED
