#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -f "$tmp/parser" "$tmp/corruption"; rmdir "$tmp"' EXIT
gcc -Wall -Wextra -Werror test-xyauto-acc.c -o "$tmp/parser"
"$tmp/parser"
gcc -O1 -Wall -Wextra -Werror -fsanitize=undefined,bounds -fno-sanitize-recover=all test-corruption.c -o "$tmp/corruption"
"$tmp/corruption"
for test in test-*.py; do
    echo "$test"
    python3 "$test"
done
