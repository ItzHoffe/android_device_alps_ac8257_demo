import hashlib,zipfile,subprocess,pathlib,os
P=pathlib.Path
def sha(x):return hashlib.sha256(x).hexdigest()
M=16*1024*1024
import json
meta25=json.loads(P('meta.json').read_text())
r26=['7c9baa4736335428896c92df46156c65f5e2899c6bef984df2fd201bf2c6161b','98b7f272bd7944f10c2c22baa8dfe153be2e8a796c32e576ab8838c9033142c0']
r25=['5bae80bdbc006cb58fadf55487dcf2fac4bdedd4cc9af78b82d145736ff2f7d1','1120d8de5f722bbdc14081064032ddf2a3fc4b7e2eee716196b1721f6b23a6b1']
names=[]
for act,tag in [('install','R27-enforcing-install'),('preflight','R27-preflight'),('rollback','R27-to-R25m-rollback')]:
 rev=act=='rollback';pre=act=='preflight'
 paths={'system':('../r26/R25m.system.img' if rev else '../r26/R26.system.img','R27.system.img',192),'vendor':('../R25.vendor.img' if rev else '../r26/R26.vendor.img','R27.vendor.img',50)}
 old=r25 if rev else r26
 name='YT5760B-'+tag+'-OrangeFox.zip'
 names.append(name)
 z=zipfile.ZipFile(name,'w',zipfile.ZIP_DEFLATED,compresslevel=5)
 new=[l.split()[0] for l in P('R27.sha256').read_text().splitlines()]
 base=P('../r2/base.sh').read_text().splitlines()
 protect='\n'.join(l for l in base if 'digest /dev/block/by-name/' in l and '/vendor)' not in l)
 start='\n'.join(base[:16])+'\n'+protect+'\n'
 assert all(x in start for x in ('Wrong system size','Unexpected boot image','Unexpected vbmeta','Wrong OrangeFox'))
 template=P('../r2/template.sh').read_text()
 t=template.split('mkdir "$scratch/ro"')[0]+'''trap 'rm -f "$scratch/part" "$scratch/list"; rmdir "$scratch"' EXIT
 idle
 cat > "$scratch/list"'''+template.split('cat > "$scratch/list"')[1]
 t=t.replace('yt25.','yt27.')
 rows=[]
 for j,(label,(a,b,c)) in enumerate(paths.items()):
  h,k=hashlib.sha256(),hashlib.sha256()
  with open(a,'rb') as f,open(b,'rb') as g:
   for i in range(c):
    x=f.read(M); y=g.read(M)
    assert len(x)==len(y)==M
    if rev and not i:
     x=bytearray(x)
     for off,before,after in meta25[label]:
      assert x[off]==before
      x[off]=after
    h.update(x);k.update(y)
    rows.append((label,i,sha(x),sha(y)))
    if x!=y:
     print('changed',label,i,flush=True)
     assert rev or label=='vendor'
     if not pre:z.writestr(f'{label}/{i}',x if rev else y)
   assert not f.read(1) and not g.read(1)
  assert h.hexdigest()==old[j] and k.hexdigest()==new[j]
 assert len(rows)==242
 meta='META-INF/com/google/android/'
 vals=old if rev else new
 tab='\n'.join(f'{p} {i} {b} {a}' if rev else f'{p} {i} {a} {b}' for p,i,a,b in rows)
 s=start+t
 if pre:s=s.split('@ENDCHECK@')[0]+'say "R26 matched. No changes."\nexit 0\n'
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
P('R25m.sha256').write_text(''.join(a+'  '+'R25m-fox.'+p+'.img'+'\n' for a,p in zip(old,paths)))
