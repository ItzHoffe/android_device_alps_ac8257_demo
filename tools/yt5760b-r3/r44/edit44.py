from pathlib import Path as P
import re,sys,stat,hashlib,os,subprocess
from xml.etree import ElementTree as ET
target=P('ven')
patch=sys.argv[1:]==['patch']
dry=sys.argv[1:]==['dry']
root=target if patch or dry else P('original')
changes={}
added=set()
def put(rel,data):
 p=target/rel
 assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1
 if patch:p.write_bytes(data)
 if not dry:assert p.read_bytes()==data
 changes[str(rel)]=hashlib.sha256(data).hexdigest()
for f,g in [('vendor_sepolicy.cil','vendor.cil'),('precompiled_sepolicy','policy.bin')]:
 rel='etc/selinux/'+f
 assert (root/rel).read_bytes()==P('../r40sleep',g).read_bytes()
 put(rel,P(g).read_bytes())
if not patch and not dry:
 exec(P('manifest.inc').read_text().split('a,b=manifest')[0])
 a,b=manifest(root),manifest(target)
 assert b.keys()-a.keys()==added
 assert not a.keys()-b.keys() and all(a[k][0]==b[k][0] for k in a)
 assert {k for k in a if a[k]!=b[k]}==set(changes)
 print('SELinux file audit passed',len(b),changes)
