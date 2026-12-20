set -eu
echo "e837416e9c0359747ba4b4fb4b1794e27a1e0a7ddaf66b631d48b7dca84602a1  libcrypto.so"|sha256sum -c -
cc=${NDK_BIN:?}/aarch64-linux-android29-clang
"$cc" -O2 -Wall -Werror -fPIE -pie -Wl,-z,now -o foxhash foxhash.c -L. -lcrypto
gcc -O2 -Wall -Werror -o hosthash foxhash.c -lcrypto
readelf -d foxhash|grep NEEDED
sha256sum foxhash
