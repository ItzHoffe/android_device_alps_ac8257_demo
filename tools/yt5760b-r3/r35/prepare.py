from pathlib import Path as P
import re
base='../r34/'
hashes=[x.split()[0] for x in P(base+'R32.sha256').read_text().splitlines()]
assert hashes==['98c9b7d66fb9c22350c9cfb99d3ad5ab93a61ada42c6df12692400a205fe14b6','3184a98313cddd74d5f93dca7e586475e9fa0ddc0c60beef1c286fd3928deabd']
for name in ['pack.py','test32.py']:
 s=P('../r32b/'+name).read_text()
 s=re.sub(r'^r31=.*$', 'r31='+repr(hashes),s,flags=re.M)
 s=s.replace("'R31.system.img'",repr(base+'R32.system.img')).replace("'../r31/R31.vendor.img'",repr(base+'R32.vendor.img'))
 s=s.replace("'R32B'","'R35'").replace('R31 matched','R34 matched').replace('R32 and current','R35 and current')
 assert 'R31.' not in s
 P(name).write_text(s)
