from pathlib import Path
import subprocess as sp, zipfile, hashlib, re, tempfile,xml.etree.ElementTree as ET
import sys
if not __debug__ or len(sys.argv)!=4 or sys.argv[1]!='r23b.img':
 raise SystemExit('Internal staging step. Run stage.py without -O.')
img,ven,archive=sys.argv[1:]
assert Path(img).is_file() and not Path(img).samefile(ven)
def dbg(c,i=img,w=False):
 p=sp.run(['debugfs']+(['-w'] if w else [])+['-R',c,i],capture_output=True,check=True)
 if w:assert len(p.stderr.splitlines())==1,p.stderr
 return p.stdout
def get(p,i=img):return dbg('cat '+p,i)
def put(p,b,label):
 assert not dbg('stat '+p)
 assert not Path('inject').exists() and not Path('ctx').exists()
 Path('inject').write_bytes(b)
 Path('ctx').write_bytes(('u:object_r:'+label+':s0\0').encode())
 for c in ['write inject '+p,'sif '+p+' mode 0100644','sif '+p+' uid 0','sif '+p+' gid 0','ea_set -f ctx '+p+' security.selinux']:dbg(c,w=True)
 Path('inject').unlink()
 Path('ctx').unlink()
 st=dbg('stat '+p).decode()
 assert get(p)==b and 'Mode:  0644' in st and 'User:     0   Group:     0' in st and label+':s0' in st,st
 print('verified',p,hashlib.sha256(b).hexdigest())
z=zipfile.ZipFile(archive)
root='files/payload/vendor/'
gpu='/odm/yt5760b-gpu/'
cfg=get('/system/etc/ld.config.28.txt').decode().split('[vendor]')[0]
allowed=set(':'.join(re.findall(r'^namespace.sphal.link.\w+.shared_libs\s*\+?=\s*(.+)$',cfg,re.M)).split(':'))
add={}
for lib,digest in [('lib','e7daef950de2d470511425011a13e7ba23d1d609133c3ecf00325a5b5caaa220'),('lib64','231d50447284ca0617cb3367d956664d363697433fb03b74713bbe7169a2123a')]:
 name=lib+'/hw/vulkan.librehu.so'
 driver=z.read(root+name)
 assert hashlib.sha256(driver).hexdigest()==digest
 assert b'ro.hardware.vulkan' in get('/system/'+lib+'/libvulkan.so')
 assert b'vulkan.' not in dbg('ls -p /'+lib+'/hw',ven)
 add[gpu+name]=(driver,'same_process_hal_file')
 def elf(b,flag):
  assert b[:4]==b'\x7fELF' and b[4]==(1 if lib=='lib' else 2) and b[18]==(40 if lib=='lib' else 183)
  with tempfile.NamedTemporaryFile() as f:
   f.write(b); f.flush()
   return sp.check_output(['readelf','-W',flag,f.name],text=True)
 def syms(b,imp):
  for row in elf(b,'--dyn-syms').splitlines():
   a=row.replace('<OS specific>: 10','IFUNC').split()
   if len(a)<8 or a[4] not in ('GLOBAL','WEAK') or a[5] not in ('DEFAULT','PROTECTED'):continue
   if imp and a[6]=='UND' and a[4]=='GLOBAL':yield a[7]
   if not imp and a[6]!='UND':
    yield a[7].replace('@@','@')
    if '@@' in a[7]:yield a[7].split('@@')[0]
 assert 'HMI' in set(syms(driver,False))
 need=set(syms(driver,True)); defs=set()
 for n in re.findall(r'Shared library: \[(.*?)\]',elf(driver,'-d'))+['libged.so']:
  for i,p in [(img,gpu+lib+'/'),(ven,'/'+lib+'/'),(img,'/system/apex/com.android.runtime.release/'+lib+'/bionic/'),(img,'/system/'+lib+'/vndk-sp-28/'),(img,'/system/'+lib+'/')]:
   b=get(p+n,i)
   if b.startswith(b'\x7fELF'):break
  else:raise ValueError(n)
  if p.startswith('/system/'):assert n in allowed,n
  if n in ('libsrv_um.so','libusc.so','libufwriter.so'):assert b==z.read(root+'librehu/ddk111/'+lib+'/'+n)
  print(lib,n,p)
  if n=='libsrv_um.so':assert '[libged.so]' in elf(b,'-d')
  defs.update(syms(b,False))
 print(len(need),'strong imports, missing',need-defs)
 assert not need-defs
for n,v in [('version',4198400),('level',0),('compute',0)]:
 f='android.hardware.vulkan.'+n
 b=z.read(root+'librehu/ddk111/permissions/'+f+'.xml')
 assert ET.fromstring(b).find('feature').attrib==dict(name=f,version=str(v))
 add['/system/etc/permissions/'+f+'.xml']=(b,'system_file')
prop='/system/build.prop'
assert all(b'ro.hardware.vulkan=' not in get(p,i) for p,i in [(prop,img),('/build.prop',ven),('/system/etc/prop.default',img)])
old=get(prop)
assert len(old)>500 and b'system_file:s0' in dbg('stat '+prop)
assert b'lowerdir=/odm/yt5760b-gpu:/vendor' in get('/system/etc/init/yt5760b-ddk111-egl.rc')
for path,(b,label) in add.items():put(path,b,label)
dbg('rm '+prop,w=True)
put(prop,old.rstrip(b'\n')+b'\nro.hardware.vulkan=librehu\n','system_file')
sp.run(['e2fsck','-fn',img],check=True)

for name in ['bin/yt5760b_acc','framework/yt5760b-quiet.jar','framework/yt5760b-media.jar']:
 assert get('/system/'+name)==Path(Path(name).name).read_bytes()
