from pathlib import Path as P
import subprocess,re
def result(policy,src,target,cls,op):
 r=subprocess.run(['tree/out/host/linux-x86/bin/sepolicy-analyze',policy,'neverallow','-n',f'neverallow {src} {target}:{cls} {op};'],capture_output=True)
 if r.returncode:assert b'neverallow violated by allow' in r.stderr+r.stdout,r
 return 'allow' if r.returncode else 'deny'
checks=set()
for f in ['regression.log','checks.log']:
 for l in P('../review7/'+f).read_text().splitlines():
  if '(expected ' not in l:continue
  verdict,src,pair,op,*_=l.split()
  checks.add((src,*pair.split(':'),op,verdict))
for l in P('../review7/sched.bin.tsv').read_text().splitlines():
 checks.add(tuple(l.split()))
baseline={row[:4] for row in checks}
for key in sorted(baseline):
 assert result('../r33/policy.bin',*key)==result('policy.bin',*key),key
print(len(baseline),'baseline permissions unchanged')
checks=set()
for dev in ['gpu_device','dri_device']:
 for op in ['open','read','write','ioctl','map','getattr']:checks.add(('mediacodec',dev,'chr_file',op,'allow'))
 checks.add(('mediacodec',dev,'chr_file','setattr','deny'))
for row in sorted(checks):assert result('policy.bin',*row[:4])==row[4],row
print(len(checks),'unique policy checks passed')

assert result('../r33/policy.bin','mediacodec','Vcodec_device','chr_file','map')=='deny'
for op in ['read','write','ioctl','open','map']:
 assert result('policy.bin','mediacodec','Vcodec_device','chr_file',op)=='allow'
for domain,op in [('mediacodec','setattr'),('untrusted_app','map'),('shell','map')]:
 assert result('policy.bin',domain,'Vcodec_device','chr_file',op)=='deny'
print('Vcodec map regression and negative checks passed')
