import hashlib,zipfile,subprocess,pathlib,os
P=pathlib.Path
def sha(x):return hashlib.sha256(x).hexdigest()
M=16*1024*1024
paths={'system':('R25m.system.img','R26.system.img',192),'vendor':('../R25.vendor.img','R26.vendor.img',50)}
old=['593461b674d50b39051a978f4706142975a1eb27563a51ca9459bab21c9bda23','abf88905fead0e61c2c40d1a450da0521a2c31d5801661da0fc524d3d0180857']
new=[l.split()[0] for l in P('R26.sha256').read_text().splitlines()]
base=P('../r2/base.sh').read_text().splitlines()
protect='\n'.join(l for l in base if 'digest /dev/block/by-name/' in l and '/vendor)' not in l)
start='\n'.join(base[:16])+'\n'+protect+'\n'
assert all(x in start for x in ('Wrong system size','Unexpected boot image','Unexpected vbmeta','Wrong OrangeFox'))
template=P('../r2/template.sh').read_text()
t=template.split('mkdir "$scratch/ro"')[0]+'''trap 'rm -f "$scratch/part" "$scratch/list"; rmdir "$scratch"' EXIT
idle
cat > "$scratch/list"'''+template.split('cat > "$scratch/list"')[1]
t=t.replace('yt25.','yt26.')
rows=[]
actions=['install','rollback','preflight']
names=['YT5760B-'+q+'-OrangeFox.zip' for q in ('R26-enforcing-install','R25m-r2-rollback','R26-preflight')]
zips=[zipfile.ZipFile(n,'w',zipfile.ZIP_DEFLATED,compresslevel=5) for n in names]
for j,(label,(a,b,c)) in enumerate(paths.items()):
 h,k=hashlib.sha256(),hashlib.sha256()
 with open(a,'rb') as f,open(b,'rb') as g:
  for i in range(c):
   x=f.read(M); y=g.read(M)
   assert len(x)==len(y)==M
   h.update(x);k.update(y)
   rows.append((label,i,sha(x),sha(y)))
   if x!=y:
    print('changed',label,i,flush=True)
    zips[0].writestr(f'{label}/{i}',y)
    zips[1].writestr(f'{label}/{i}',x)
  assert not f.read(1) and not g.read(1)
 assert h.hexdigest()==old[j] and k.hexdigest()==new[j]
assert len(rows)==242
meta='META-INF/com/google/android/'
for z,act in zip(zips,actions):
 rev=act=='rollback';pre=act=='preflight'
 vals=old if rev else new
 tab='\n'.join(f'{p} {i} {b} {a}' if rev else f'{p} {i} {a} {b}' for p,i,a,b in rows)
 s=start+t
 if pre:s=s.split('@ENDCHECK@')[0]+'say "R25m matched. No changes."\nexit 0\n'
 for k,v in dict(ROWS=tab,ALTERNATE='|| [ "$actual" = "$target" ]' if rev else '',VERIFY='' if pre else '[ "$source" = "$target" ] || extract',ENDCHECK='',SYSTEM=vals[0],VENDOR=vals[1],PROTECTED=protect).items():s=s.replace('@'+k+'@',v)
 assert '@' not in s and s.count('of="$dev"')==int(not pre) and 'mount -t' not in s
 subprocess.run(['sh','-n'],input=s.encode(),check=True)
 z.writestr(meta+'update-binary',s)
 z.writestr(meta+'updater-script','# Checked by update-binary\n')
 z.close()
 with zipfile.ZipFile(z.filename) as zz:
  assert zz.testzip() is None
  assert len(zz.namelist())==len(set(zz.namelist()))==2+(0 if pre else sum(a!=b for p,i,a,b in rows))
  print(z.filename,P(z.filename).stat().st_size,flush=True)
P('OrangeFox.sha256').write_text(''.join(sha(P(n).read_bytes())+'  '+n+'\n' for n in names))
P('R25m.sha256').write_text(''.join(a+'  '+paths[p][0]+'\n' for a,p in zip(old,paths)))
