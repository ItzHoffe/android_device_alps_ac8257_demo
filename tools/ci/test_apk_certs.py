#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Run with python3 -I tools/ci/test_apk_certs.py after librehu/fetch_apks.sh."""

import subprocess
import sys
from pathlib import Path

APPS = Path(__file__).resolve().parents[2] / "librehu"
HELPER = "userapps/LibreHUHelper.apk"
MANAGER = "ksunext/KernelSUNext.apk"

# The manager is a valid, separately signed APK pinned by fetch_apks.sh.
# Require its actual signer so a missing file or a parser error cannot pass.
MANAGER_CERT = "79e590113c4c4c0c222978e413a5faa801666957b1212a328e46c00c69821bf7"


def check(*apks, reject=False):
    result = subprocess.run(
        [sys.executable, "-I", "check_certs.py", *apks],
        cwd=APPS, capture_output=True, text=True, check=False,
    )
    status = 1 if reject else 0
    error = f"{MANAGER}: unexpected certificate {MANAGER_CERT}" if reject else ""
    if result.returncode != status or result.stderr.strip() != error:
        sys.exit(f"FAIL {apks}: exit {result.returncode}\n{result.stdout}{result.stderr}")
    if HELPER in apks and f"{HELPER}: LibreHU key (" not in result.stdout:
        sys.exit(f"FAIL {apks}: missing LibreHU certificate result")
    print(f"OK   {'rejected' if reject else 'accepted'}: {', '.join(apks)}")


if __name__ == "__main__":
    check(HELPER)
    check(MANAGER, reject=True)
    # A batch must fail regardless of the position of the wrong certificate.
    check(HELPER, MANAGER, reject=True)
    check(MANAGER, HELPER, reject=True)
