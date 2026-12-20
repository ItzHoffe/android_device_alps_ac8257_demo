from pathlib import Path as P
import re
s=P('../r37/prepare.py').read_text().replace('R37','R38').replace('R36','R37').replace('../r36','../r37')
s=re.sub(r'assert hashes==.*','assert hashes=='+repr([x.split()[0] for x in P('R37.sha256').read_text().splitlines()]),s)
s+=r"""
p=P('pack.py')
old='417eb8323d2e47770aace9b173721dffd0027aaac5d39603513fd3353108f9c9'
new='2427f9af90100ae0a8af4334c7970486535e23db348c32d9aca75f9d4fbcffe1'
anchor=' s=s.replace(line,guard)'
assert p.read_text().count(anchor)==1
p.write_text(p.read_text().replace(anchor,anchor+f'''
 assert s.count("{old}")== (1 if pre else 2)
 if not rev:s=s.replace("{old}","{new}")
'''))
"""
P('prepare.py').write_text(s)
