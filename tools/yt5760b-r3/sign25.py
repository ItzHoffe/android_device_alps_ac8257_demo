from pathlib import Path as P
import hashlib,subprocess as sp,collections,concurrent.futures,zipfile,os,sys
def sha(data): return hashlib.sha256(data).hexdigest()
def der(file):return sp.check_output(['openssl','x509','-in',file,'-outform','DER'])
keys=P('/root/.local/share/yt5760b-signing/lineage-17.1')
old=P('tree/build/target/product/security')
roles={'testkey':'releasekey','platform':'platform','shared':'shared','media':'media','networkstack':'networkstack'}
certs={der(old/(k+'.x509.pem')):der(keys/(v+'.x509.pem')) for k,v in roles.items()}
mapping={sha(der(old/(k+'.x509.pem'))):v for k,v in roles.items()}
new={role:sha(der(keys/(role+'.x509.pem'))) for role in roles.values()}
assert not set(mapping)&set(new.values()) and len(set(new.values()))==5
assert {tuple(l.split()) for l in (keys/'fingerprints').read_text().splitlines()}=={(v,k) for k,v in new.items()}
def inventory(name):
    result=collections.defaultdict(list)
    for l in P(name).read_text().splitlines():
        h,f=l.split(' ',1)
        result[P(f)].append(h)
    return result
before=inventory('orig.txt')
legacy=inventory('legacy.txt')
if set(legacy)!={P('system/system/priv-app/CtsShimPrivPrebuilt/CtsShimPrivPrebuilt.apk'),P('vendor/app/GalaProvider/GalaProvider.apk')}:
    raise RuntimeError('Unexpected legacy inputs')
for p,h in legacy.items():
    if before[p]!=['UNVERIFIED'] or len(h)!=1 or h[0] not in mapping: raise RuntimeError(p)
    before[p]=h
host=P('tree/out/host/linux-x86')
def sign(f):
    hs=before[f]
    if not set(hs)&set(mapping):return
    if len(hs)!=1: raise RuntimeError(str(f))
    role=mapping[hs[0]]
    out=P('signed')/f
    out.parent.mkdir(parents=True,exist_ok=True)
    sp.run(['tree/prebuilts/jdk/jdk8/linux-x86/bin/java','-Xmx4096m','-Djava.library.path='+str(host/'lib64'),'-jar',host/'framework/signapk.jar',keys/(role+'.x509.pem'),keys/(role+'.pk8'),f,out],check=True)
    with zipfile.ZipFile(out) as z, zipfile.ZipFile(f) as orig:
        def payload(a):return {i.filename:(i.file_size,i.CRC) for i in a.infolist() if not i.filename.upper().startswith('META-INF/') and not i.is_dir()}
        assert payload(z)==payload(orig),f
    print(role,f,flush=True)
if __name__=='__main__':
    if not __debug__ or any(h==['UNVERIFIED'] for h in before.values()):raise RuntimeError('Review all input signatures')
    with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(sign,before))
