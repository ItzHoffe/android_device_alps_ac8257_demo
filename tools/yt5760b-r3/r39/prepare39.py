from pathlib import Path as P
import re
s=P('../r38/prepare.py').read_text().replace('R38','R39-volume').replace('R37','R38').replace('../r37','../r38')
s=re.sub(r'assert hashes==.*','assert hashes=='+repr([x.split()[0] for x in P('R38.sha256').read_text().splitlines()]),s)
P('prepare.py').write_text(s)
