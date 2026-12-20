from pathlib import Path as P
import re
s=P('../r39v/prepare.py').read_text().replace('R39-volume','R40').replace('R38 matched','R39 matched').replace('../r38/','../r39v/')
s=re.sub(r'assert hashes==.*','assert hashes=='+repr([x.split()[0] for x in P('R39.sha256').read_text().splitlines()]),s)
P('prepare.py').write_text(s)
