"""Run with python3 on Linux. Only operate on a regular copy of the exact R3 system."""
import hashlib
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

def debug(image, command, write=False):
    return subprocess.check_output(['debugfs'] + (['-w'] if write else []) + ['-R',command,str(image)])

def main():
    if not __debug__:
        raise SystemExit('Validation requires Python assertions')
    root = Path(__file__).resolve().parent
    recipe = root / ('fix-' + sys.argv[1] + '.py')
    if recipe not in root.glob('fix-*.py'):
        raise SystemExit('Unknown experiment')
    transform = runpy.run_path(str(recipe))['transform']
    source, output = map(Path, sys.argv[2:4])
    assert source.is_file() and source.stat().st_size == 3072*1024*1024
    with source.open('rb') as src, output.open('xb') as dst:
        digest = hashlib.sha256()
        for block in iter(lambda: src.read(1048576), b''):
            digest.update(block)
            dst.write(block)
    assert digest.hexdigest() == '3706ff815db1df052181ce966dcee3ce6c6df1ec094cb45f48cf6263092981af'
    usb = recipe.name == 'fix-usb-resume.py'
    name = '/init.usb.configfs.rc' if usb else '/odm/yt5760b-init.ac8257.rc'
    original = debug(output,'cat '+name)
    if recipe.name == 'fix-legacy-services.py':
        vendor = Path(sys.argv[4])
        assert vendor.is_file()
        project = debug(vendor,'cat /etc/init/hw/init.project.rc')
        updated, filtered = transform(original,project)
        dest = '/odm/yt-project.rc'
        assert not debug(output,'stat '+dest)
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            p = Path(tmp)/'filtered'
            p.write_bytes(filtered)
            debug(output,'ea_get -f '+tmp+'/context '+name+' security.selinux')
            debug(output,'write '+str(p)+' '+dest,True)
            debug(output,'set_inode_field '+dest+' mode 0100644',True)
            debug(output,'ea_set -f '+tmp+'/context '+dest+' security.selinux',True)
            debug(output,'ea_get -f '+tmp+'/copy '+dest+' security.selinux')
            assert (Path(tmp)/'copy').read_bytes() == (Path(tmp)/'context').read_bytes()
            assert debug(output,'cat '+dest)==filtered
    else:
        updated = transform(original)
    blocks = list(map(int,debug(output,'blocks '+name).split()))
    assert blocks == list(range(blocks[0],blocks[0]+len(blocks)))
    assert len(original) == len(updated) and original != updated
    with output.open('r+b') as dst:
        dst.seek(blocks[0]*4096)
        assert dst.read(len(original)) == original
        dst.seek(blocks[0]*4096)
        dst.write(updated)
    assert debug(output,'cat '+name)==updated
    subprocess.run(['e2fsck','-fn',output],check=True)
    with output.open('rb') as src:
        print(hashlib.file_digest(src,'sha256').hexdigest(),output)

if __name__ == '__main__':
    main()
