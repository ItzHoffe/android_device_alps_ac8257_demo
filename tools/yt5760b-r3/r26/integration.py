from pathlib import Path as P
import hashlib,os
def sha(x):return hashlib.sha256(x).hexdigest()
def write(f,b):
 f=P(f)
 def meta():
  info=f.stat()
  assert info.st_nlink==1 and f.is_file() and not f.is_symlink()
  return info.st_mode,info.st_uid,info.st_gid,{a:os.getxattr(f,a) for a in os.listxattr(f)}
 m=meta()
 assert 'security.selinux' in m[-1]
 f.write_bytes(b)
 assert f.read_bytes()==b and meta()==m
 print(f,sha(b))
s=P('system/system')
v=P('vendor/etc/selinux')
a=s/'bin/yt5760b_acc'
assert sha(a.read_bytes())=='63a7eaae2944b0046ef7338b0b80db049ae2c0b0a34d4f38d90a52fa3bd9378c'
x=P('yt5760b_acc').read_bytes()
assert sha(x)=='8654683062492b59364a20498756206cfc0efc20e26d2dd88e9b2d6323f11816' and b'/sys/fs/selinux/enforce' not in x
write(a,x)
rc=s/'etc/init/yt5760b-media.rc'
assert rc.read_bytes().count(b'u:r:shell:s0')==1
write(rc,rc.read_bytes().replace(b'u:r:shell:s0',b'u:r:yt26_media:s0').replace(b'app_process64 /system/bin',b'app_process64 -Xint -Xusejit:false /system/bin'))
fc=v/'vendor_file_contexts'
assert b'/dev/ttyS2' not in fc.read_bytes()
write(fc,fc.read_bytes()+b'/dev/ttyS2    u:object_r:yt26_mcu_device:s0\n')
import os,pathlib
for n in ('yt5760b-media','yt5760b-acc'):
 f=pathlib.Path('system/system/etc/init/'+n+'.rc')
 s=f.read_bytes()
 assert s.count(b'    stdio_to_kmsg\n')==1
 a=os.getxattr(f,'security.selinux')
 f.write_bytes(s.replace(b'    stdio_to_kmsg\n',b''))
 assert os.getxattr(f,'security.selinux')==a
