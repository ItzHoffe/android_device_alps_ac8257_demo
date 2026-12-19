#!/usr/bin/env python3
"""R25 offline policy only. Requires R24 strict_policy.py candidate."""
from pathlib import Path
import re,sys,subprocess
src,tools=map(Path,sys.argv[1:])
expected={'plat_sepolicy.cil':{'su','backuptool'},
          'vendor_sepolicy.cil':set('mtk_hal_light myspl xyautocpnavi xyautocpzip xyautoupdatezip xycommand xydelinsidefiles xylog xyrminsidefiles'.split())}
files=['plat_sepolicy.cil','28.0.cil','plat_pub_versioned.cil','vendor_sepolicy.cil','ged-ioctl.cil']
for name in files:
    text=(src/name).read_text()
    found=re.findall(r'(?m)^\(typepermissive (\w+)\)$',text)
    if set(found)!=expected.get(name,set()) or len(found)!=len(set(found)):
        raise ValueError((name,found))
    with open(name,'x') as out:
        out.write(re.sub(r'(?m)^\(typepermissive \w+\)$','',text))
subprocess.run([str(tools/'secilc'),'-m','-M','true','-G','-c','31','-o','r25.bin','-f','/dev/null']+files,check=True)
result=subprocess.check_output([str(tools/'sepolicy-analyze'),'r25.bin','permissive'],text=True)
if result.strip(): raise RuntimeError(result)
print('Strict compilation passed. No permissive domains. Offline only.')
