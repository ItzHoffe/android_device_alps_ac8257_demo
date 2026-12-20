"""Run in Ryzen review6 with revision 5 system and vendor mounted read-only at sys and ven."""
import difflib, hashlib, os, re, subprocess, tempfile
from pathlib import Path as P

tools = P(os.environ['POLICY_BIN'])
root = P('sys/init.rc')
board = P('sys/odm/yt5760b-init.ac8257.rc')
wifi = P('ven/etc/init/hw/init.connectivity.rc')
policy = P('ven/etc/selinux/precompiled_sepolicy')
hashes = {
    root: 'eeed9c91895fa12116aaef3d7141abb35c7ff63354c94c5fce00938c1c3103e8',
    board: 'ce78d93df1dfa54ab6929f13146b07b7ecbb59098bc688aa81190011cd1eaf08',
    wifi: 'dac2cda31ae206b2ba3ac0c651b08bbdc09bafdfbd7f8ffc8a8e4b97f7058d5e',
    policy: '4dd3d12a102cad72768054dde43df585ecefc69b5e38fb3c4d7369dd826bbc3c',
}
for path, digest in hashes.items():
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path
assert 'import /odm/yt5760b-init.ac8257.rc' in root.read_text().splitlines()
assert 'import ${ro.vendor.rc}init.connectivity.rc' in board.read_text().splitlines()
assert 'ro.vendor.rc=/vendor/etc/init/hw/' in P('ven/default.prop').read_text().splitlines()

def post(text):
    active = False
    for line in text.splitlines():
        words = line.split('#')[0].split()
        if not words:
            continue
        if words[0] in ('on', 'service', 'import'):
            active = words == ['on', 'post-fs-data']
        elif active:
            yield ' '.join(words)

common = list(post(root.read_text()))
dirs = ['mkdir /data/misc/wifi 0770 wifi wifi',
        'mkdir /data/misc/wifi/sockets 0770 wifi wifi',
        'mkdir /data/misc/dhcp 0770 dhcp dhcp']
for cmd in dirs:
    assert common.count(cmd) == 1
remove = {board: ['mkdir /data/misc/dhcp 0770 dhcp wifi',
                  'chown dhcp wifi /data/misc/dhcp'], wifi: dirs[:2]}

def parse(path):
    run = subprocess.run([tools/'host_init_verifier', path], capture_output=True, text=True)
    return run.returncode, re.sub(r'^host_init_verifier: .*?: [0-9]+: ', '', run.stderr, flags=re.M)

patch = []
with tempfile.TemporaryDirectory() as tmp:
    for source, cmds in remove.items():
        old = source.read_text()
        assert old.encode() == source.read_bytes()
        new = old
        for cmd in cmds:
            line = '    ' + cmd + '\n'
            assert old.count(line) == 1 and list(post(old)).count(cmd) == 1
            new = new.replace(line, '')
        if source == board:
            new = new.replace('    # dhcp server\n\n    # dhcpv6 server', '    # dhcpv6 server')
        assert list(post(new)) == [x for x in post(old) if x not in cmds]
        if source == wifi:
            for suffix in ('', '/wpa', '/wpa/sockets'):
                assert 'mkdir /data/vendor/wifi'+suffix+' 0770 wifi wifi' in list(post(new))
        out = P(tmp)/source.name
        out.write_text(new)
        before, after = parse(source), parse(out)
        assert before == after, (before, after)
        if source == wifi:
            assert after[0] == 0
        else:
            assert after[0] != 0 and '4 error(s)' in after[1]
        print(source, 'unchanged verifier diagnostics')
        patch.extend(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                     'a/'+str(source), 'b/'+str(source)))
for domain in ('init', 'vendor_init'):
    for label in ('wifi_data_file', 'wpa_socket', 'dhcp_data_file'):
        for op in ('search', 'create', 'setattr', 'add_name'):
            rule = f'neverallow {domain} {label}:dir {op};'
            r = subprocess.run([tools/'sepolicy-analyze', policy, 'neverallow', '-n', rule],
                               capture_output=True, text=True)
            if domain == 'init':
                assert r.returncode != 0 and 'neverallow violated by allow' in r.stdout+r.stderr, rule
            else:
                assert r.returncode == 0, rule
P('ownership.patch').write_text(''.join(patch))
print('24 policy checks passed. Four commands removed, no policy edits.')
