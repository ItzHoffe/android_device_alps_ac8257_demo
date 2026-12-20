from pathlib import Path as P
import re
base='../r33/'
hashes=[x.split()[0] for x in P(base+'R32.sha256').read_text().splitlines()]
assert hashes==['eee940f1dc0c15d272dd55c3c9b8c0bee74c3c1b3b6ea867b40b3d799c824465','f7dc91a4f8a5058cd75e0c6a08a59e1c4ab600a26134431aad19890d0366afb1']
for name in ['pack.py','test32.py']:
 s=P('../r32b/'+name).read_text()
 s=re.sub(r'^r31=.*$', 'r31='+repr(hashes),s,flags=re.M)
 s=s.replace("'R31.system.img'",repr(base+'R32.system.img')).replace("'../r31/R31.vendor.img'",repr(base+'R32.vendor.img'))
 s=s.replace("'R32B'","'R34'").replace('R31 matched','R33 matched').replace('R32 and current','R34 and current')
 assert 'R31.' not in s
 P(name).write_text(s)
