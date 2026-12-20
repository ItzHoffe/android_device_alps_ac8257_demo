from pathlib import Path as P
import os,hashlib,stat,sys
target=P(sys.argv[1])
patch=sys.argv[2:]==['patch']
root=target if patch else P('original')
changes={}
def put(rel,data):
 p=target/rel
 assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and os.getxattr(p,'security.selinux')
 if patch:p.write_bytes(data)
 assert p.read_bytes()==data
 changes[rel]=hashlib.sha256(data).hexdigest()
assert target.name in ('sys','ven')
rel='odm/yt5760b-init.ac8257.rc' if target.name=='sys' else 'etc/init/hw/init.ac8257.rc'
old=(root/rel).read_bytes()
lines=[l for l in old.splitlines(True) if b'/data/misc/gps' in l]
assert len(lines)==1 and lines[0].strip()==b'mkdir /data/misc/gps 0770 gps system'
assert b'chown 10093 graphics /dev/sw_sync' in old
put(rel,old.replace(lines[0],b''))
if target.name=='sys':
 rel='system/build.prop'
 old=(root/rel).read_bytes()
 for k in (b'ro.config.media_vol_steps=',b'ro.config.media_vol_default='):
  assert k not in old
 put(rel,old+b'\n# YT5760B local media scale. Preserve a low default on new routes.\nro.config.media_vol_steps=63\nro.config.media_vol_default=5\n')
 rel='system/framework/yt5760b-media.jar'
 assert hashlib.sha256((root/rel).read_bytes()).hexdigest()=='9166a06607a5d750afc0bc117a3f91b295042d3dae8a8120b63dd825233a5bd3'
 put(rel,P('media.jar').read_bytes())
if target.name=='ven':
 for f,g,prior in [('vendor_sepolicy.cil','vendor.cil','../r37/vendor.cil'),('precompiled_sepolicy','policy.bin','../r37/policy.bin'),('vendor_property_contexts','props',None)]:
  rel='etc/selinux/'+f
  orig=(root/rel).read_bytes()
  data=P(g).read_bytes()
  if prior:assert orig==P(prior).read_bytes()
  else:assert data==orig+P('props39').read_bytes()
  put(rel,data)
if not patch:exec(P('manifest.inc').read_text())
