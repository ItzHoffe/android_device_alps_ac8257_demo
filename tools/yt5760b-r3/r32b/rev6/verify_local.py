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
baseline=p.parent/'YT5760B-R32B-rev5'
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
assert (p/'candidate.cil').read_bytes()==(baseline/'candidate.cil').read_bytes()
for name,n in [('checks.log',137),('regression.log',220)]:
 rows=[l for l in (p/name).read_text().splitlines() if '(expected ' in l]
 assert len(rows)==n and all(l.split()[0]==l.split()[-1][:-1] for l in rows)
assert '24 policy checks passed' in (p/'ownership.log').read_text()
print('357 policy assertions and 24 ownership checks verified')
assert [x for x in (p/'ownership.patch').read_text().splitlines() if x.startswith('-    ') and not x.startswith('-    #')]==[
 '-    mkdir /data/misc/dhcp 0770 dhcp wifi','-    chown dhcp wifi /data/misc/dhcp',
 '-    mkdir /data/misc/wifi 0770 wifi wifi','-    mkdir /data/misc/wifi/sockets 0770 wifi wifi']
assert not any(x.startswith('+') and not x.startswith('+++ ') for x in (p/'ownership.patch').read_text().splitlines())
for digest in ['280b6e8da530daa132591bdacb8eabaa4350c4449cbb83acfc43f2df746d30a8','391809e3207bd12d1c73374ebc0d9bbf83dd42ad6303a8fbee37dd8c12d093d7']:
 assert digest in (p/'image.log').read_text()
assert 'R32 and current R25m images verified byte for byte' in (p/'rehearsal.log').read_text()
assert len(tables)==3
print('Verified init cleanup and rollback rehearsal')
