from sign25 import *
import io
def metadata(f):
    st=f.stat()
    return (st.st_mode,st.st_uid,st.st_gid,{a:os.getxattr(f,a) for a in os.listxattr(f)})
def write(f,b):
    if not f.is_file() or f.is_symlink() or f.stat().st_nlink!=1: raise RuntimeError(f)
    meta=metadata(f)
    assert 'security.selinux' in meta[-1],f
    f.write_bytes(b)
    assert metadata(f)==meta and f.read_bytes()==b,f
    print(sha(b),f,flush=True)
assert __debug__
staged=inventory('signed.txt')
for part in ('system','vendor'):
    src=sp.check_output(['findmnt','-n','-o','SOURCE','--mountpoint',part],text=True).strip()
    if not src.startswith('/dev/loop'): raise RuntimeError(src)
    path=sp.check_output(['losetup','-n','-O','BACK-FILE',src],text=True).strip()
    if P(path).resolve()!=(P.cwd()/('R25.'+part+'.img')):raise RuntimeError(path)
assert len(before)==164 and len(staged)==161
assert set(before)==set(p for part in ('system','vendor') for p in P(part).rglob('*.apk') if p.is_file() and not p.is_symlink())
for f,hs in before.items():
    assert len(hs)==1
    if hs[0] not in mapping: continue
    s=P('signed')/f
    assert staged[s]==[new[mapping[hs[0]]]],s
    write(f,s.read_bytes())
plat=P('system/system/etc/selinux')
vend=P('vendor/etc/selinux')
mac=plat/'plat_mac_permissions.xml'
xml=mac.read_bytes()
for a,b in certs.items(): xml=xml.replace(a.hex().encode(),b.hex().encode())
for role in ('platform','media','networkstack'):
    assert der(keys/(role+'.x509.pem')).hex().encode() in xml
write(mac,xml)
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(keys/'releasekey.x509.pem','releasekey.x509.pem')
write(P('system/system/etc/security/otacerts.zip'),buf.getvalue())
for f in [P('system/system/build.prop'),P('vendor/build.prop')]:
    write(f,f.read_bytes().replace(b'test-keys',b'release-keys'))
assert (plat/'mapping/28.0.cil').read_bytes()==P('policy/28.0.cil').read_bytes()
for f in (plat/'plat_sepolicy.cil',vend/'vendor_sepolicy.cil',vend/'plat_pub_versioned.cil'):
    data=(P('policy')/f.name).read_bytes()
    if f.name=='vendor_sepolicy.cil':data+=b'\n'+P('policy/ged-ioctl.cil').read_bytes()
    write(f,data)
for f,version in [(plat/'plat_sepolicy_and_mapping.sha256','29.0'),(vend/'precompiled_sepolicy.plat_and_mapping.sha256','28.0')]:
    write(f,(sha((plat/'plat_sepolicy.cil').read_bytes()+(plat/'mapping'/(version+'.cil')).read_bytes())+'\n').encode())
write(vend/'precompiled_sepolicy',P('r25.bin').read_bytes())
