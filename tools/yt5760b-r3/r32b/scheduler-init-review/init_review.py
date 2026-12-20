"""Generate and validate scratch copies only. Never write into mounted images."""
import hashlib, os, subprocess, xml.etree.ElementTree as ET
from pathlib import Path as P

odm = P('sys/odm/yt5760b-init.ac8257.rc')
audio = P('ven/etc/init/vendor.autochips.hardware.audio@1.0-service.rc')
atci = P('ven/etc/init/atcid.rc')
tools = P(os.environ['POLICY_BIN'])
mkdir = b'    mkdir /data/vendor/audiohal 0771 system audio'
assert P('ven/etc/init/android.hardware.audio@4.0-service-mediatek.rc').read_bytes().startswith(
    b'on post-fs-data\n'+mkdir+b'\n')
assert any(h.findtext('name')=='vendor.mediatek.hardware.atci' and
           h.findtext('version')=='1.0' and h.findtext('interface/name')=='IAtcid' and
           h.findtext('interface/instance')=='default'
           for h in ET.parse('ven/etc/vintf/manifest.xml').findall('hal'))
changes = {
 odm: ('280b6e8da530daa132591bdacb8eabaa4350c4449cbb83acfc43f2df746d30a8', [
    (b'    chmod -R 0777 /avm\n', b''),
    (b'    mknod /dev/Vcodec c 160 0\n', b''),
    (b'    mknod /dev/devmap c 196 0;\n', b''),
    (b'    user radio gps system wifi\n', b'    user radio\n')]),
 audio: ('84d8c1251fe4bea2a2c8cbca804a5c35d0435abc1e4e5d0b3ecbd7d05a45da61', [(mkdir,b'')]),
 atci: ('27fceea2e5b79074e59b7ff785cd077d58eb1372f9c36d259974a1927ee83179', [
    (b'    user system wifi\n', b'    user system\n')])
}
def verify(f):
    r=subprocess.run([tools/'host_init_verifier',f],capture_output=True,text=True)
    return r.returncode,r.stdout+r.stderr
for f,(digest,edits) in changes.items():
    data=f.read_bytes()
    assert hashlib.sha256(data).hexdigest()==digest
    rc,log=verify(f)
    assert rc and f'with {len(edits)+int(f==atci)} error(s)' in log, log
    for old,new in edits:
        assert data.count(old)==1
        data=data.replace(old,new)
    dest=P('candidate')/f
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data)
    rc,log=verify(dest)
    if f==atci:
        assert rc and 'with 1 error(s)' in log and 'not in the known set of hidl_interfaces' in log and 'vendor.mediatek.hardware.atci@1.0::IAtcid' in log, log
        print('ATCI interface missing from host verifier registry. Device VINTF declaration confirmed.')
    else:
        assert rc==0,log
    print(f,len(edits),'syntax errors removed',hashlib.sha256(data).hexdigest())
