"""Compose R13 files from extracted private inputs. Never writes to a partition."""
from pathlib import Path
import argparse
import hashlib
import re
import runpy
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent

def recipe(name):
    return runpy.run_path(str(HERE / ('fix-' + name + '.py')))['transform']

def usb_rules(generic, vendor):
    assert hashlib.sha256(vendor).hexdigest() == 'd32745a79de2ead2f27cad0eb2ee27cad136fd7d283c4635019f7d8294ea15d7'
    src = recipe('usb-resume')(generic)
    output, removed = [], []
    for action in re.split(rb'(?m)(?=^on )', src):
        match = re.search(rb'property:sys.usb.config=((?:mtp|ptp|rndis)(?:,adb)?) ', action)
        if match and b'/UDC ' in action:
            assert action.count(b'/UDC ') == 1 and b'start adbd' not in action
            removed.append(match[1])
            action = b'# XYAuto delegates ' + match[1] + b' binding to init.ac8257.usb.rc\n\n'
        output.append(action)
    assert sorted(removed) == sorted(x+y for x in (b'mtp', b'ptp', b'rndis') for y in (b'', b',adb'))
    rm = b'    rm /config/usb_gadget/g1/configs/b.1/f3\n'
    assert src.count(rm) == 1
    rc = b''.join(output).replace(rm, rm+rm.replace(b'/f3', b'/f4'))
    assert len(rc) < len(src)
    return rc.ljust(len(src), b'\n')

def audio_rules(rc, hal):
    assert 'service vendor.audio-hal-4-0 ' in hal and '\n    oneshot' in hal
    assert not re.search(r'(?m)^\s*onrestart', hal)
    i = rc.index(b'    onrestart restart vendor.audio-hal-2-0\n')
    j = rc.index(b'\n\n', i)
    assert rc.count(b'onrestart') == rc[i:j].count(b'onrestart') == 3
    return rc[:i] + b'    onrestart restart vendor.audio-hal-4-0'.ljust(j-i) + rc[j:]

def matrix(a, b):
    kernels = re.findall(r'<kernel version="4\.19\.42">.*?</kernel>', b, re.S)
    assert len(kernels) == 9 and 'CONFIG_NETFILTER_XT_MATCH_OWNER' in kernels[0]
    kernels[0] = kernels[0].replace('CONFIG_NETFILTER_XT_MATCH_OWNER', 'CONFIG_NETFILTER_XT_MATCH_QTAGUID')
    assert a.count('</compatibility-matrix>') == 1 and '4.19.42' not in a
    text = a.replace('</compatibility-matrix>', '\n    <!-- YT5760B FCM3 vendor with 4.19 and qtaguid owner match -->\n    ' + '\n    '.join(kernels) + '\n</compatibility-matrix>')
    ET.fromstring(text)
    return text.encode()

def compose(root, vendor):
    init = vendor / 'etc/init'
    rc, project = recipe('legacy-services')(
        (root/'odm/yt5760b-init.ac8257.rc').read_bytes(),
        (init/'hw/init.project.rc').read_bytes())
    for name in ('cpu-governor', 'init-cleanup'):
        rc = recipe(name)(rc)
    assert b'import /vendor/etc/init/hw/init.ac8257.usb.rc' in rc
    prop = (root/'system/product/build.prop').read_bytes()
    assert b'ro.boot.wificountrycode=' not in prop
    return {
        'odm/yt5760b-init.ac8257.rc': rc,
        'odm/yt-project.rc': project,
        'init.usb.configfs.rc': usb_rules((root/'init.usb.configfs.rc').read_bytes(), (init/'hw/init.ac8257.usb.rc').read_bytes()),
        'system/etc/init/audioserver.rc': audio_rules((root/'system/etc/init/audioserver.rc').read_bytes(), (init/'android.hardware.audio@4.0-service-mediatek.rc').read_text()),
        'system/etc/vintf/compatibility_matrix.3.xml': matrix(*[(root/f'system/etc/vintf/compatibility_matrix.{i}.xml').read_text() for i in (3, 4)]),
        'system/product/build.prop': prop.rstrip(b'\n') + b'\n\n# YT5760B Wi-Fi fallback for Denmark\nro.boot.wificountrycode=DK\n',
    }

if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Validation requires Python assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'vendor', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    files = compose(args.root, args.vendor)
    args.output.mkdir()
    for name, data in files.items():
        dest = args.output/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        print(hashlib.sha256(data).hexdigest(), name)
