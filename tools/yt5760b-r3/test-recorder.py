from pathlib import Path
import runpy,sys,tempfile,time
root=Path(__file__).resolve().parent
r=runpy.run_path(str(root/'power-review.py'))
a=lambda x:list(r['analyze'](x))
boot='1'*36
d='[ 11.000] /dev/input/event0: EV_KEY KEY_POWER DOWN'
u='[ 11.500] /dev/input/event0: EV_KEY KEY_POWER UP'
assert a([boot,d,u])[0].endswith('0.500s')
assert a([boot,d,d,u])[0].endswith('0.500s')
for split in [['GAP',boot],['2'*36],['START',boot]]:
 assert not any('paired' in v for v in a([boot,d,*split,u]))
assert not any('paired' in v for v in a([boot,d,u.replace('event0','event1')]))
assert 'unknown' in a([boot,d])[0]
with tempfile.TemporaryDirectory() as tmp:
 path=Path(tmp)/'fake.keys'
 stub='import sys;sys.stdin.read();print('+repr(boot)+');print('+repr(d)+');print("unrelated");print('+repr(u)+')'
 r['keys']([sys.executable,'-c',stub],time.monotonic()+1.8,path)
 data=path.read_text()
 assert 'unrelated' not in data and data.count('GAP')>=2 and len(a(data.splitlines()))==data.count('GAP'),data
print('Pair, repeats, disconnect, reboot, listener restart, source mismatch, missing UP and simulated reconnect passed')
