from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import subprocess,tempfile
def load(pattern):
    p=next(Path('.').glob(pattern)).resolve()
    assert sha256(p.read_bytes()).hexdigest()==p.with_suffix('.zip.sha256').read_text().split()[0]
    with ZipFile(p) as z:
        assert z.testzip() is None
        b=z.read('boot.img')
        s=z.read('META-INF/com/google/android/update-binary').decode()
    assert len(b)==10485760 and 'ro.orangefox.release.version' in s
    assert 'f676676439aa85c95b32aeafc9bd85164e569d5c4ed97d00b46e44fc1190372c' in s
    body=s[s.index('T=$(mktemp'):]
    assert '/dev/block' not in body
    return p,b,body
new=load('*boot-test*.zip')
old=load('*boot-to-R21*.zip')
assert sha256(old[1]).hexdigest()=='417eb8323d2e47770aace9b173721dffd0027aaac5d39603513fd3353108f9c9'
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'mock'
    p.write_bytes(old[1])
    for z,b,body in (new,old):
        script="""set -eu
B=$PWD/mock
ZIP=$1
say(){ echo "$*"; }
idle(){ :; }
fail(){ exit 42; }
digest(){ sha256sum "$1"|cut -d' ' -f1; }
sync(){ :; }
""" + body
        subprocess.run(['sh','-c',script,'test',str(z)],cwd=d,check=True)
        assert p.read_bytes()==b
    p.write_bytes(b'wrong')
    assert subprocess.run(['sh','-c',script,'test',str(z)],cwd=d).returncode==42
    assert p.read_bytes()==b'wrong'
print('Boot test, exact R21 rollback and wrong input rejection passed')
