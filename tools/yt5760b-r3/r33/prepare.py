from pathlib import Path as P
import re
base='../r32b-rev9/'
hashes=[x.split()[0] for x in P(base+'R32.sha256').read_text().splitlines()]
assert hashes==['6d68be43fc10fee787838597f3b82f89fa20f9c3e6f6c775adc89883a2b6d947','7e281d4630edc330d696d166c022138a01f09fb1f9a856df1e31490c57dc0c13']
for name in ['pack.py','test32.py']:
 s=P('../r32b/'+name).read_text()
 s=re.sub(r'^r31=.*$', 'r31='+repr(hashes),s,flags=re.M)
 s=s.replace("'R31.system.img'",repr(base+'R32.system.img')).replace("'../r31/R31.vendor.img'",repr(base+'R32.vendor.img'))
 s=s.replace("'R32B'","'R33'").replace('R31 matched','R32B rev9 matched').replace('R32 and current','R33 and current')
 assert 'R31.' not in s
 P(name).write_text(s)

