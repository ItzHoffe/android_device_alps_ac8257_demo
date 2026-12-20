"""Stage only the audited R44 hardware files into a local, ignored directory."""
from pathlib import Path
import hashlib,sys,stat,shutil,subprocess
root=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
dst=root/'payload'
if not src.is_mount() or 'ro' not in subprocess.check_output(['findmnt','-n','-o','OPTIONS','--target',src],text=True).strip().split(','):
    sys.exit('Use a read-only R44 mount')
files=[*src.glob('odm/yt*rc'),*src.glob('odm/yt5760b-fstab*'),*src.glob('odm/yt5760b-gpu/**/*'),
       src/'system/bin/yt5760b_acc',src/'system/usr/keylayout/Mtk_Extern_Touchscreen.kl',
       *src.glob('system/framework/yt5760b-*.jar'),*src.glob('system/etc/permissions/android.hardware.vulkan.*.xml'),
       src/'system/etc/permissions/android.hardware.usb.host.xml']
files += [src/('system/etc/init/yt5760b-'+name+'.rc') for name in ['acc','media','ddk111-egl']]
items={}
for f in sorted(files):
    m=f.lstat().st_mode
    if stat.S_ISDIR(m):continue
    if not stat.S_ISREG(m):sys.exit('Unexpected link or device '+str(f))
    items[f.relative_to(src)]=hashlib.sha256(f.read_bytes()).hexdigest()
manifest=''.join(f'{v}  {k}\n' for k,v in items.items())
if '--record' in sys.argv and not (root/'payload.sha256').exists():
    (root/'payload.sha256').write_text(manifest)
if manifest!=(root/'payload.sha256').read_text():sys.exit('R44 payload mismatch')
for k in items:
    out=dst/k
    out.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src/k,out)
    out.chmod(0o755 if k.parent==Path('system/bin') else 0o644)
print(len(items),'verified files')
