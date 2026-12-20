"""Generate matched, unsigned OrangeFox R2 packages from raw ext4 images on the build host."""
import hashlib, pathlib, sys, zipfile, subprocess, re
P=pathlib.Path
M=16<<20
meta='META-INF/com/google/android/'
def sha(data): return hashlib.sha256(data).hexdigest()
def require(ok,detail):
    if not ok: raise ValueError(detail)
def generate(base,out,system=None,vendor=None):
    base=P(base)
    out=P(out)
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    template=base/'YT5760B-R44-enforcing-install-OrangeFox.zip'
    require(sha(template.read_bytes())=='f9769295651c1e807338cd70ffc7df1d0df8af00c845308bf3f9aadc0f94237a','template')
    with zipfile.ZipFile(template) as z:
        script=z.read(meta+'update-binary').decode()
        helper=z.read('foxhash')
    table=re.findall(r'^(system|vendor) (\d+) ([0-9a-f]{64}) ([0-9a-f]{64})$',script,re.M)
    require(len(table)==242,'source range count')
    candidates={'system':system,'vendor':vendor}
    rows=[]
    full={}
    backup=system is None
    with zipfile.ZipFile(out/('R44-payload.zip' if backup else 'restore-unsigned.zip'),'x',8,compresslevel=3) as rev, zipfile.ZipFile(out/'test-unsigned.zip','x',8,compresslevel=3) if not backup else __import__('contextlib').nullcontext() as test:
        for part,count in [('system',192),('vendor',50)]:
            old=base/('R32.'+part+'.img')
            new=P(candidates[part] or old)
            require(old.stat().st_size==new.stat().st_size==count*M,part+' size')
            x,y=hashlib.sha256(),hashlib.sha256()
            with old.open('rb') as a,new.open('rb') as b:
                for i in range(count):
                    u=a.read(M)
                    v=b.read(M)
                    if i==0: require(v[1080:1082]==b'\x53\xef','raw ext4 required')
                    h,k=sha(u),sha(v)
                    p,n,_,want=table[len(rows)]
                    require((p,int(n),want)==(part,i,h),'R44 preimage')
                    x.update(u);y.update(v)
                    rows.append((part,i,h,k))
                    if backup or h!=k:
                        rev.writestr(f'{part}/{i}',u)
                        if test:test.writestr(f'{part}/{i}',v)
            full[part]=(x.hexdigest(),y.hexdigest())
            require(x.hexdigest() in script,'R44 partition digest')
        if not backup:
            require(full['system'][0]!=full['system'][1],'unchanged system')
            for z,reverse in [(test,False),(rev,True)]:
                lines=''.join(f'{p} {i} {k} {h}\n' if reverse else f'{p} {i} {h} {k}\n' for p,i,h,k in rows)
                s=script[:script.index('system 0 ')]+lines+script[script.index('\nLIST\n')+1:]
                s=s.replace('[ "$dev" = "$vendor" ] || fail "Vendor only"','[ "$dev" = "$vendor" ] || [ "$dev" = "$system" ] || fail "Unexpected destination"')
                if reverse:
                    s=s.replace('[ "$actual" = "$source" ]  || fail','[ "$actual" = "$source" ] || [ "$actual" = "$target" ] || fail')
                    require('= "$target" ] || fail "Unexpected $part' in s,'rollback guard')
                else:
                    for h,k in full.values():s=s.replace(h,k)
                require('Vendor only' not in s and s.count('of="$dev"')==1 and 'Requires OrangeFox R2' in s,'write scope')
                subprocess.run(['sh','-n'],input=s,text=True,check=True)
                z.writestr('foxhash',helper)
                z.writestr(meta+'update-binary',s)
                z.writestr(meta+'updater-script','# Checked by update-binary\n')
    for f in out.glob('*.zip'):
        with zipfile.ZipFile(f) as z:
            direction=f.name.startswith('test')
            for p,i,h,k in rows:
                name=f'{p}/{i}'
                if backup or h!=k: require(sha(z.read(name))==(k if direction else h),name)
                else:require(name not in z.namelist(),name)
            print(f.name,'verified',len(rows),'ranges',flush=True)
    (out/'images.txt').write_text(''.join(f'{p} {h} {k}\n' for p,(h,k) in full.items()))
if __name__=='__main__':generate(*sys.argv[1:])
