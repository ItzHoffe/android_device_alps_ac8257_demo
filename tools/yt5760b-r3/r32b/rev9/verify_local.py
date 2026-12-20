from pathlib import Path
import zipfile,hashlib
p=Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x).hexdigest()
fox=p.parent/'YT5760B-OrangeFox'/'landscape-r2'
allowed=[sha((fox/s/'recovery.img').read_bytes()) for s in ('rollback-orangefox','test')]
assert len(set(allowed))==2
assert (p/'R25m.sha256').read_bytes().split()==(p.parent/'YT5760B-R32/R25m.sha256').read_bytes().split()
tables={}
for l in (p/'OrangeFox.sha256').read_text().splitlines():
 h,n=l.split()
 assert sha((p/n).read_bytes())==h
 role='rollback' if 'rollback' in n else 'preflight' if 'preflight' in n else 'install'
 with zipfile.ZipFile(p/n) as z:
  assert z.testzip() is None
  meta='META-INF/com/google/android/'
  s=z.read(meta+'update-binary').decode()
  assert s.count('case "$recovery_hash" in '+'|'.join(allowed)+') ;; *) fail "Wrong OrangeFox image";; esac')==(2 if role=='preflight' else 3)
  assert all(t in s for t in ['Unexpected boot image','Unexpected vbmeta','Unmount system, vendor and userdata first','Wrong board'])
  assert 'mount -t' not in s and s.count('of="$dev"')==int(role!='preflight')
  rows=s.split("<<'LIST'\n")[1].split('\nLIST')[0].splitlines()
  tbl={}; members={meta+'update-binary',meta+'updater-script'}
  for r in rows:
   part,i,a,b=r.split()
   tbl[part,int(i)]=(a,b)
   if a!=b and role!='preflight':
    f=part+'/'+i
    v=z.read(f)
    assert len(v)==16777216 and sha(v)==b
    members.add(f)
  assert len(rows)==len(tbl)==242 and set(tbl)=={(k,i) for k,c in [('system',192),('vendor',50)] for i in range(c)}
  assert len(members)==len(z.namelist()) and members==set(z.namelist())
  tables[role]=tbl
  print(role,len(members)-2,'payloads verified')
assert tables['install']==tables['preflight']
assert all(b==tables['rollback'][i][0] for i,(a,b) in tables['install'].items())
print('All source and destination ranges agree')
baseline=p.parent/'YT5760B-R32B-rev8'
for role in ('install','rollback'):
 archive=next(baseline.glob('*'+role+'-OrangeFox.zip'))
 with zipfile.ZipFile(archive) as z:
  lines=z.read('META-INF/com/google/android/update-binary').decode().split("<<'LIST'\n")[1].split('\nLIST')[0].splitlines()
  for line in lines:
   part,i,a,b=line.split()
   x,y=tables[role][part,int(i)]
   if role=='install':assert x==a
   else:assert y==b
  assert len(lines)==242
print('Original R31 input and R25m destination confirmed')
label='(genfscon sysfs /devices/platform/bootdevice/mmc_host/mmc0/mmc0:0001/block/mmcblk0/queue/scheduler (u object_r sysfs_io_sched_tuneable ((s0) (s0))))'
assert (p/'scheduler.cil').read_text().strip()==label
assert (p/'candidate.cil').read_text().split()==(baseline/'candidate.cil').read_text().split()
for name,n in [('checks.log',161),('regression.log',220)]:
 rows=[l for l in (p/name).read_text().splitlines() if '(expected ' in l]
 assert len(rows)==n and all(l.split()[0]==l.split()[-1][:-1] for l in rows)
assert (p/'checks.log').read_text().splitlines()[-2:]==['0 1',label.replace('/devices','"/devices').replace('scheduler ', 'scheduler" ')]
print('381 policy assertions verified and scheduler label confirmed')
assert 'Confirmed one-second delay after modem ready' in (p/'image.log').read_text()
assert '10 denied access controls verified' in (p/'init.log').read_text()
assert 'Four init scripts verified' in (p/'init.log').read_text()
assert 'Verified lz4, swapon and 75% zram configuration' in (p/'image.log').read_text()
for f,h in {
  "sys/odm/yt5760b-init.ac8257.rc": "23fcf402f42d91a592b62de5e8e0a361c9694b8e3f4ccc952963b6506ca0e1f4",
  "sys/odm/yt-project.rc": "a18e435708d7adc334f6d18500136d28e0f529c250aebb6408557a8a19ee0ee4",
  "ven/etc/init/merged_hal_service.rc": "f14f83ce8990248c011def30a8f86470231cf57ffb3e03efe84e4b419e121789",
  "ven/etc/init/hw/init.ago.rc": "062983dfd5ab0382b52b1eb86d64b3692ee29e11a05d3ec0018c57cea3ff9570"
}.items():
 assert h in (p/'image.log').read_text()
 if f.endswith('.rc'):
  assert f in (p/'init.log').read_text() and h in (p/'init.log').read_text()
assert 'R32 and current R25m images verified byte for byte' in (p/'rehearsal.log').read_text()
assert len(tables)==3
print('Verified init corrections and rollback rehearsal')
