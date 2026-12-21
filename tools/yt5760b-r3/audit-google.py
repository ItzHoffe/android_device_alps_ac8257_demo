"""Audit an optional, unpacked Android 10 arm64 integration set. Never install it."""
import argparse
import pathlib
import re
import subprocess
import xml.etree.ElementTree as ET
import zipfile

def require(test, reason):
    if not test:
        raise ValueError(reason)

def inspect(apk, expected):
    info = subprocess.check_output(['aapt', 'dump', 'badging', apk], text=True)
    package = re.search(r"^package: name='([^']+)'", info, re.M).group(1)
    sdk = re.search(r"^sdkVersion:'(\d+)'", info, re.M)
    require(sdk and int(sdk.group(1)) <= 29, 'Requires Android 10 compatibility')
    require(" split='" not in info.splitlines()[0], 'Supply complete standalone packages')
    certs = subprocess.check_output(['apksigner','verify','--min-sdk-version','29',
                                    '--print-certs',apk], text=True)
    ids = re.findall(r'certificate SHA-256 digest: ([0-9a-f]{64})', certs)
    require(package in expected and ids == [expected[package]], 'Signer mismatch or unexpected package')
    with zipfile.ZipFile(apk) as z:
        abis = {p.split('/')[1] for p in z.namelist() if p.startswith('lib/') and p.endswith('.so')}
    require(not abis or 'arm64-v8a' in abis, 'Missing ARM64 native code')
    if package == 'com.google.android.gsf':
        manifest = subprocess.check_output(['aapt','dump','xmltree',apk,'AndroidManifest.xml'], text=True)
        require(re.search(r'android:authorities.*com\.google\.android\.gsf\.gservices\b',manifest),
                'Google Services Framework provider missing')
    return package

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('bundle', type=pathlib.Path)
    parser.add_argument('trusted_signers', type=pathlib.Path)
    args = parser.parse_args()
    expected = dict(line.split() for line in args.trusted_signers.read_text().splitlines() if line.strip())
    required = {'com.google.android.gms','com.google.android.gsf','com.android.vending'}
    require(set(expected) == required, 'Supply three independently trusted certificate digests')
    found = [inspect(apk, expected) for apk in args.bundle.glob('priv-app/*/*.apk')]
    require(set(found)==required and len(found)==3, 'Incomplete or duplicate package set')
    allowed = {p.get('name') for xml in args.bundle.glob('etc/permissions/*.xml')
               for p in ET.parse(xml).findall("./privapp-permissions[@package='com.google.android.gms']/permission")}
    require('android.permission.LOCATION_HARDWARE' in allowed, 'GMS privileged permission missing')
    print('Input checks passed. Still verify API 29 signatures, existing package versions and free space.')

if __name__ == '__main__':
    main()
