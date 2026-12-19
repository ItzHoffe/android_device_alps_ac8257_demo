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
baseline=p.parent/'YT5760B-R32B-rev4'
for role in ('install','rollback'):
 archive=next(baseline.glob('*'+role+'-OrangeFox.zip'))
 with zipfile.ZipFile(archive) as z:
  lines=z.read('META-INF/com/google/android/update-binary').decode().split("<<'LIST'\n")[1].split('\nLIST')[0].splitlines()
  for line in lines:
   part,i,a,b=line.split()
   x,y=tables[role][part,int(i)]
   if part=='system':assert (x,y)==(a,b)
   if role=='install':assert x==a
   else:assert y==b
  assert len(lines)==242
print('Original R31 input and R25m destination confirmed')
assert (p/'candidate.cil').read_text().split()==((baseline/'candidate.cil').read_text()+' '+(p/'led.cil').read_text()).split()
labels=['(genfscon sysfs /devices/platform/leds-ac8x/leds/'+name+'-backlight/brightness (u object_r sysfs_leds ((s0) (s0))))' for name in ('lcd','button')]
assert (p/'led.cil').read_text().splitlines()==labels
for name,n in [('checks.log',137),('regression.log',220)]:
 rows=[l for l in (p/name).read_text().splitlines() if '(expected ' in l]
 assert len(rows)==n and all(l.split()[0]==l.split()[-1][:-1] for l in rows)
print('357 policy assertions verified')

assert (p/'R32.sha256').read_text().splitlines()[0]==(baseline/'R32.sha256').read_text().splitlines()[0]
assert (p/'R32.sha256').read_text().splitlines()[1]!=(baseline/'R32.sha256').read_text().splitlines()[1]
print('Revision 4 system payload preserved and vendor policy change confirmed')
expected=['0 2']+[s.replace('/devices','"/devices').replace('brightness ', 'brightness" ') for s in sorted(labels)]
expected+=['/devices/platform/leds-ac8x/leds/'+name+'-backlight/brightness sysfs sysfs_leds' for name in ('lcd','button')]
assert (p/'diff.log').read_text().splitlines()==expected
print('Verified only two brightness label additions')
