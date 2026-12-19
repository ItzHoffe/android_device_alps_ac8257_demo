"""Offline R24 policy conflict analysis. Never installs the output."""
from pathlib import Path
import collections, hashlib, re, subprocess, sys
FILES=['plat_sepolicy.cil','28.0.cil','plat_pub_versioned.cil','vendor_sepolicy.cil']
PIN=['ca9077f45d46cf4480d77e34ab858732630fa9ad25640dcbbaf6ef438d9e900a', '4918e9ab6e913f411a916267a73b28a70661c5a9bfefc151fa61fe5d702ef173', '5d8b5e1e31a752c068ed506c61409f6154764b3848dd823a3bd8f24b88a5f438', 'ad13333b06d43a0ecd4eda3c5f8d0a88707e372719db564782352788ed2f75e0']
def rule(line):
    tokens=line.replace('(',' ').replace(')',' ').split()
    if tokens[0] not in ('allow','neverallow') or line.count('(')!=3:
        raise ValueError(line)
    return tokens[1],tokens[2],tokens[3],set(tokens[4:])
def compile_policy(tag,extra=()):
    cmd=[sys.argv[1],'-m','-M','true','-G','-c','31','-o',tag+'.bin','-f','/dev/null']+FILES+list(extra)
    result=subprocess.run(cmd,capture_output=True,text=True)
    s=result.stderr+result.stdout
    Path(tag+'.log').write_text(s)
    failures=re.split(r'(?m)^neverallowx? check failed at ',s)[1:]
    print(tag,len(failures),result.returncode,flush=True)
    if result.returncode and not failures:raise RuntimeError(s[:600])
    return failures
def attr(expr):
    if expr not in names:
        name='yt24_intersection_'+str(len(names))
        names[expr]=name
        attrs.extend(['(typeattribute '+name+')','(typeattributeset '+name+' '+expr+')','(expandtypeattribute ('+name+') true)'])
    return names[expr]
def minus(x,y):return attr('(and ('+x+') (not ('+y+')))')
def intersect(x,y):return x if x==y else attr('(and ('+x+') ('+y+'))')
def narrow(line,conflicts):
    # Split the source/target rectangle. Keep non-conflicting permissions,
    # unaffected sources, and the unaffected targets of overlapping sources.
    # This can only subtract grants. Preserve self as a diagonal relation.
    a,b,c,p=rule(line)
    parts=[(a,b,p)]
    for x,y,z,q in conflicts:
        if c!=z or not p&q:raise ValueError((line,x,y,z,q))
        rest=[]
        for u,v,r in parts:
            if r-q:rest.append((u,v,r-q))
            if not r&q:continue
            if v=='self':
                forbidden=x if y=='self' else intersect(x,y)
                rest.append((minus(u,forbidden),v,r&q))
            elif y=='self':
                if u!=v or u not in concrete:raise ValueError((u,v,x,y))
                # Both sides denote the same single type and the compiler found a match.
            else:
                if u!=x and u not in concrete:rest.append((minus(u,x),v,r&q))
                if v!=y and (v not in concrete or y=='property_type'):rest.append((intersect(u,x),minus(v,y),r&q))
        parts=rest
    return ['(allow %s %s (%s (%s)))'%(u,v,c,' '.join(sorted(r))) for u,v,r in parts]
if __name__=='__main__':
    if not __debug__:raise SystemExit('Checks must be enabled')
    if len(sys.argv)!=2: raise SystemExit('Pass the LineageOS 17.1 host secilc path')
    if any(Path(f).exists() for f in FILES): raise SystemExit('Run in an empty scratch output with input/ containing the originals')
    original={}
    for file,pin in zip(FILES,PIN):
        src=Path('input',file).read_bytes()
        assert hashlib.sha256(src).hexdigest()==pin,(file,hashlib.sha256(src).hexdigest())
        Path(file).write_bytes(src)
        original[file]=src.decode().splitlines()
    concrete={l.split()[1].rstrip(')') for ls in original.values() for l in ls if l.startswith('(type ')}
    names={}; attrs=[]; report=[]
    for phase in ('strict',):
        for step in range(2):
            failures=compile_policy(phase+str(step))
            if not step:
                if len(failures)!=179 or 'Only first' in Path('strict0.log').read_text():
                    raise RuntimeError('Expected complete Android 10 diagnostics for all 179 baseline failures')
            elif failures:
                raise RuntimeError('Remaining conflicts; inspect strict1.log')
            if not failures:break
            edits=collections.defaultdict(list)
            for fail in failures:
                lines=fail.splitlines()
                if '(neverallowx ' in lines[1]:
                    assert 'ioctl file (0x0)' in lines[1]
                    continue
                forbidden=rule(lines[1])
                for i,l in enumerate(lines):
                    hit=re.fullmatch(r'    allow at (\S+.cil):(\d+).*',l)
                    if not hit:continue
                    f,n=hit.groups()
                    if f not in FILES or f=='28.0.cil':raise ValueError(f)
                    if not step: assert original[f][int(n)-1].strip()==lines[i+1].strip(),l
                    edits[f,int(n)-1].append(forbidden)
            if not edits:break
            for file in FILES:
                ls=Path(file).read_text().splitlines()
                out=[]
                for idx,line in enumerate(ls):
                    # Property backing files are outside the generic file ioctl
                    # whitelist. Remove only the property_type intersection.
                    if not step and line.startswith('(allow ') and '(file (' in line and 'ioctl' in line:
                        a,b,c,p=rule(line)
                        if b!='self' and 'ioctl' in p:
                            edits[file,idx].append((a,'property_type','file',{'ioctl'}))
                    if (file,idx) in edits:
                        updated=narrow(line,edits[file,idx])
                        report.append((phase,file,line,updated))
                        out.extend(updated)
                    else:out.append(line)
                Path(file).write_text('\n'.join(out+attrs)+'\n')
                attrs.clear()
            import json
            Path('report.json').write_text(json.dumps(report,indent=2))
    for file,ls in original.items():
        fixed=Path(file).read_text().splitlines()
        for keyword in ('(neverallow','(allowx','(permissive'):
            assert [l for l in ls if l.startswith(keyword)]==[l for l in fixed if l.startswith(keyword)]
    assert not failures
    assert not compile_policy('ged',['ged-ioctl.cil'])
    print('Strict comparison complete. Offline review only.')
