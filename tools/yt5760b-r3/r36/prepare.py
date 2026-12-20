from pathlib import Path as P
import re
base='../r35/'
hashes=[x.split()[0] for x in P(base+'R32.sha256').read_text().splitlines()]
assert hashes==['4415290251e90f91cb6755613b9eaf4b6d8b196a226b978d24a91afb54c425f7','159739542f8b231f91923f8f7427eea177fc4e959251e628b84463f0ffd39c17']
for name in ['pack.py','test32.py']:
 s=P('../r32b/'+name).read_text()
 s=re.sub(r'^r31=.*$', 'r31='+repr(hashes),s,flags=re.M)
 s=s.replace("'R31.system.img'",repr(base+'R32.system.img')).replace("'../r31/R31.vendor.img'",repr(base+'R32.vendor.img'))
 s=s.replace("'R32B'","'R36'").replace('R31 matched','R35 matched').replace('R32 and current','R36 and current')
 assert 'R31.' not in s
 P(name).write_text(s)
