import hashlib
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


OUT = Path(__file__).resolve().parent
D = OUT.parent / 'YT5760B-LineageOS-17.1/ddk111-egl-test/power-acc-followup'
BASE = OUT.parent / 'YT5760B-R21-DSP'
TEMPLATE = BASE / 'YT5760B-LineageOS-R21-DSP-I2S1-test-stock-TWRP.zip'
TEMPLATE_NEW = BASELINE_HASH = '417eb8323d2e47770aace9b173721dffd0027aaac5d39603513fd3353108f9c9'
TEMPLATE_OLD = '3de26cc62bba7966840b1a3c4295c57906748d5093d442ee902b09ab445c52d9'
META = 'META-INF/com/google/android/'
repack = runpy.run_path(str(D.parent / 'repack-boot.py'))
run, split_kernel, config, ramdisk = (repack[key] for key in ('run', 'split_kernel', 'config', 'ramdisk'))
MKBOOT, AVB, PAGE = (repack[key] for key in ('MKBOOT', 'AVB', 'PAGE'))


def sha(content):
    return hashlib.sha256(content).hexdigest()


def build(original, work):
    old_path = work / 'current' / 'boot.img'
    old_path.parent.mkdir()
    old_path.write_bytes(original)
    new_path = work / 'boot.img'
    print(run(AVB, 'verify_image', '--image', str(old_path)).strip())
    args = shlex.split(run(MKBOOT / 'unpack_bootimg.py', '--boot_img', str(old_path),
                           '--out', str(work), '--format=mkbootimg'))
    kernel = Path(args[args.index('--kernel') + 1])
    old_image, dtb = split_kernel(kernel.read_bytes())
    candidate = (OUT / 'Image.gz').read_bytes()
    new_image, suffix = split_kernel(candidate)
    assert not suffix and dtb.startswith(bytes.fromhex('d00dfeed'))
    assert config(new_image) == config(old_image) == (OUT / '.config').read_bytes()
    assert sha(candidate)==Path('kernel.sha256').read_text().split()[0]
    registration = Path('registration.txt').read_text().splitlines()
    assert registration[0].endswith(' t yt_sync_register') and registration[1].split()[0] == sha(candidate)
    assert b'R16 USB0 PHY restart' in new_image and b'R16 USB0 PHY restart' in old_image
    assert new_image != old_image
    for marker in (b'R21 DSP selected audi2s1-mode1',b'R20 CMDQ ARM2 handoff acknowledged',b'R20 DSP recovering first-packet NACK',b'R19 CMDQ imported vendor DP command',b'R18 DSP failed:',b'R18 DSP %s complete',b'R17 wake=',b'R17 suspend result=',b'R17 kernel_restart',b'R17 PMIC power',b'R17 uevent subsystem=',b'com.rifsxd.ksunext',b'136db427de2219e96541d35963340853207a26c2e7be3989b8db1f8220e40eb8'):
        assert marker in new_image, marker
    assert b'79e590113c4c4c0c222978e413a5faa801666957b1212a328e46c00c69821bf7' not in new_image
    assert (BASE / '.config').read_bytes() == (OUT / '.config').read_bytes()
    assert (BASE / 'Module.symvers').read_bytes() == (OUT / 'Module.symvers').read_bytes()
    assert (BASE / 'Image.gz').read_bytes()+dtb == kernel.read_bytes()
    assert (BASE / 'kernel.release').read_bytes() == (OUT / 'kernel.release').read_bytes()
    assert sha((OUT / 'Module.symvers').read_bytes()) == 'be2e53a709cf0db23dcbff16238381892438f44bc0197139217722b8659a14f8'
    kernel.write_bytes(candidate + dtb)
    run(MKBOOT / 'mkbootimg.py', *args, '--output', str(new_path))
    with new_path.open('r+b') as image:
        image.seek(28)
        image.write(original[28:32])
    run(AVB, 'add_hash_footer', '--image', str(new_path), '--partition_name', 'boot',
        '--partition_size', str(len(original)), '--algorithm', 'NONE', '--hash_algorithm', 'sha256')
    print(run(AVB, 'verify_image', '--image', str(new_path)).strip())
    result = new_path.read_bytes()
    assert len(result) == len(original) == 10 * 1024**2
    assert result[:8] == original[:8] and result[12:576] == original[12:576]
    assert result[608:PAGE] == original[608:PAGE] and ramdisk(result) == ramdisk(original)
    assert result[PAGE:PAGE + len(candidate + dtb)] == candidate + dtb
    return result


def package(mode, image, current, template, metadata):
    assert template.count(TEMPLATE_NEW) == template.count(TEMPLATE_OLD) == 3
    assert template.count('of="$B"') == 2
    installer = template.replace(TEMPLATE_NEW, sha(image)).replace(TEMPLATE_OLD, sha(current))
    installer = installer.replace('/tmp/yt-i2s1-r21.', '/tmp/yt-sync-r37.')
    installer = installer.replace("ac8257_demo_1g_32","yt5760b_arm64_419").replace('[ -n "$(getprop ro.twrp.version)" ]','[ "$(getprop ro.orangefox.release.version)" = R12.0 ] && [ "$(getprop ro.bootmode)" = recovery ]')
    installer = installer.replace("96cb46842dd35f380cfead593091ec0396beddf435efa4b845b887d3d1fad752","f676676439aa85c95b32aeafc9bd85164e569d5c4ed97d00b46e44fc1190372c").replace("stock TWRP","OrangeFox R2")
    guard="""idle(){
 for n in 26 30 31 38; do
  id=$(cat /sys/class/block/mmcblk0p$n/dev) || fail "No partition identifier"
  awk -v id="$id" '$3==id {bad=1} END{exit (!NR || bad)}' /proc/self/mountinfo || fail "Partitions mounted"
 done
}
idle
"""
    installer=installer.replace('B=/dev/block/mmcblk0p26',guard+'B=/dev/block/mmcblk0p26').replace('if dd if=', 'idle\nif dd if=')
    assert 'ro.orangefox' in installer and 'TWRP' not in installer and installer.count('of="$B"')==2
    assert '\nidle\nif dd' in installer
    subprocess.run(['bash', '--posix', '-n'], input=installer, text=True, check=True)
    members = {'boot.img': image, META + 'update-binary': installer.encode('ascii'),
               META + 'updater-script': metadata}
    path = OUT / f'YT5760B-LineageOS-{mode}-OrangeFox-R2.zip'
    with ZipFile(path, 'w', ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    with ZipFile(path) as archive:
        assert archive.testzip() is None and all(archive.read(k) == v for k, v in members.items())
    digest = sha(path.read_bytes())
    path.with_suffix('.zip.sha256').write_text(f'{digest}  {path.name}\n', encoding='ascii')
    print(f'{mode} boot {sha(image)} and ZIP {digest}')


if __name__ == '__main__':
    with ZipFile(TEMPLATE) as base:
        assert base.testzip() is None
        original = base.read('boot.img')
    assert sha(original) == BASELINE_HASH
    with ZipFile(TEMPLATE) as archive:
        template = archive.read(META + 'update-binary').decode('ascii')
        metadata = archive.read(META + 'updater-script')
    with TemporaryDirectory() as name:
        candidate = build(original, Path(name))
    package('R37-boot-test', candidate, original, template, metadata)
    package('R37-boot-to-R21-rollback', original, candidate, template, metadata)
