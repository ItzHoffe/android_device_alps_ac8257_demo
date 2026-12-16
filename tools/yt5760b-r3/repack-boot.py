import hashlib
import pathlib
import shlex
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib


OUT = pathlib.Path(__file__).resolve().parent
BOOT_ZIP = OUT.parents[1] / "YT5760B-V7-panel-acc-brightness-r2/YT5760B-V7-panel-acc-brightness-r2-test.zip"
BOOT_HASH = "59f02fe77a8a1b56d7850a9d6a094d260646906a0640c2ed11bd095e0a6306e7"
SDK = pathlib.Path(sys.argv[1])
MKBOOT = SDK / "system/tools/mkbootimg"
AVB = SDK / "external/avb/avbtool.py"
PAGE = 2048


def run(tool, *args):
    return subprocess.check_output([sys.executable, str(tool), *args], text=True)


def split_kernel(blob):
    gz = zlib.decompressobj(31)
    image = gz.decompress(blob)
    assert gz.eof and image[56:60] == b"ARM\x64"
    return image, gz.unused_data


def config(image):
    return zlib.decompress(image.split(b"IKCFG_ST", 1)[1], 31)


def ramdisk(boot):
    size, _, ramdisk_size = struct.unpack_from("<III", boot, 8)
    offset = PAGE + (size + PAGE - 1) // PAGE * PAGE
    return boot[offset:offset + ramdisk_size]


def main():
    with zipfile.ZipFile(BOOT_ZIP) as archive:
        original = archive.read("boot.img")
    assert hashlib.sha256(original).hexdigest() == BOOT_HASH
    candidate = (OUT / "Image.gz").read_bytes()
    image, trailing = split_kernel(candidate)
    assert not trailing
    new_config = config(image)
    assert b'CONFIG_MTK_GPU_VERSION="rgx clark m1.11ED5425693"\n' in new_config
    assert b"CONFIG_OVERLAY_FS=y\n" in new_config
    assert b"CONFIG_YT5760B_ACC_WAKE_GUARD=y\n" in new_config
    with tempfile.TemporaryDirectory() as name:
        temp = pathlib.Path(name)
        (temp / "baseline").mkdir()
        old_path = temp / "baseline/boot.img"
        new_path = temp / "boot.img"
        old_path.write_bytes(original)
        print(run(AVB, "verify_image", "--image", str(old_path)))
        options = shlex.split(run(MKBOOT / "unpack_bootimg.py", "--boot_img", str(old_path),
                                  "--out", str(temp), "--format=mkbootimg"))
        kernel = pathlib.Path(options[options.index("--kernel") + 1])
        old_kernel, dtb = split_kernel(kernel.read_bytes())
        assert b'CONFIG_MTK_GPU_VERSION="rgx clark m1.9ED4971894"\n' in config(old_kernel)
        assert dtb.startswith(bytes.fromhex("d00dfeed"))
        kernel.write_bytes(candidate + dtb)
        run(MKBOOT / "mkbootimg.py", *options, "--output", str(new_path))
        with new_path.open("r+b") as output:
            output.seek(28)
            output.write(original[28:32])
        run(AVB, "add_hash_footer", "--image", str(new_path), "--partition_name", "boot",
            "--partition_size", str(len(original)), "--algorithm", "NONE", "--hash_algorithm", "sha256")
        print(run(AVB, "verify_image", "--image", str(new_path)))
        image = new_path.read_bytes()
        assert len(image) == len(original) == 10 * 1024**2
        assert image[:8] == original[:8] and image[12:576] == original[12:576] and image[608:PAGE] == original[608:PAGE]
        assert ramdisk(image) == ramdisk(original)
        assert image[PAGE:PAGE + len(candidate + dtb)] == candidate + dtb
    (OUT / "ddk111-boot.img").write_bytes(image)
    (OUT / "baseline-boot.img").write_bytes(original)
    (OUT / "kernel.config").write_bytes(new_config)
    print("New boot SHA-256:", hashlib.sha256(image).hexdigest())
    print("Original boot arguments, ramdisk and panel DTB verified")


if __name__ == "__main__":
    main()
