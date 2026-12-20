from pathlib import Path as P
import os,hashlib,stat,sys
def sha(x):return hashlib.sha256(x).hexdigest()
target=P(sys.argv[1])
patch=sys.argv[2:] == ['patch']
root=target if patch else P('original')
if target.name=='sys':
 assert b'import /odm/yt5760b-init.ac8257.rc' in (target/'init.rc').read_bytes().splitlines()
 rel='odm/yt5760b-init.ac8257.rc'
 before='23fcf402f42d91a592b62de5e8e0a361c9694b8e3f4ccc952963b6506ca0e1f4'
 mode=b'0660'
else:
 assert target.name=='ven'
 assert sha((target/'etc/selinux/precompiled_sepolicy').read_bytes())=='00af223b90cdd2e94cb44a5fbb5009224bce8b630a57f59b42ce4d4b3b213599'
 rel='etc/init/hw/init.ac8257.rc'
 before='2efe2ba6f254ef36753c183d1bc67bd6e6999d5ed35350a4be8cdaa023780a9c'
 mode=b'0666'
p=target/rel
assert not p.is_symlink() and p.is_file() and p.stat().st_nlink==1 and os.getxattr(p,'security.selinux')
old=(root/rel).read_bytes()
assert sha(old)==before
assert old.count(b'/dev/sw_sync')==2
s=old.replace(b'chmod '+mode+b' /dev/sw_sync',b'chmod 0660 /dev/sw_sync').replace(b'chown system graphics /dev/sw_sync',b'chown 10093 graphics /dev/sw_sync')
lines=[x.strip() for x in s.splitlines() if b'/dev/sw_sync' in x]
assert lines==[b'chmod 0660 /dev/sw_sync',b'chown 10093 graphics /dev/sw_sync']
if target.name=='sys':
 assert s.split(b'chown 10093 graphics')[0].rsplit(b'\non ',1)[1].splitlines()[0]==b'post-fs-data'
if patch:p.write_bytes(s)
assert p.read_bytes()==s
changes={rel:sha(s)}
if not patch:exec(P('manifest.inc').read_text())
