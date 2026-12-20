"""Offline review. Read mounted revision 7 files and emit separate scratch copies."""
from pathlib import Path as P
import hashlib, os, re, subprocess

b=P(os.environ['POLICY_BIN'])
odm=P('sys/odm/yt5760b-init.ac8257.rc')
lin=P('sys/system/etc/init/lineage-system.rc')
ims=P('ven/etc/init/init.volte_imsm_93.rc')
policy=P('ven/etc/selinux/precompiled_sepolicy')
for f,h in {
 odm:'047e9e370751cbff244cb8ab0a38bc1f04c84d77bf70d741e50de7ca1d149fb1',
 lin:'4d228491bf628c32eaae1655dad94fffa35ba85d7442e631b6c19858d2314c7c',
 ims:'345683ac3a67a956a8c9875af0a59b54b35d6981209c5dc6ad6dd9d0373ee03f',
 policy:'d3bf5bdea0aad30a07b900689ca1992ae2ef7bea42205e9cd4b0e41f088dd270'
}.items():
 assert hashlib.sha256(f.read_bytes()).hexdigest()==h,f
for t,allow in [('audio_data_file',False),('mtk_audiohal_data_file',True)]:
 for op in ('search','create','setattr'):
  r=subprocess.run([b/'sepolicy-analyze',policy,'neverallow','-n',
    f'neverallow vendor_init {t}:dir {op};'],text=True,capture_output=True)
  if allow:
   assert r.returncode and 'neverallow violated by allow' in r.stderr+r.stdout
  else:
   assert r.returncode==0
assert 'mkdir /data/misc/audioserver 0700 audioserver audioserver' in P('sys/init.rc').read_text()
assert 'mkdir /data/vendor/audiohal 0771 system audio' in P('ven/etc/init/android.hardware.audio@4.0-service-mediatek.rc').read_text()
for name in ('launchpppoe','mbimd'):
 assert not os.path.lexists(P('ven/bin')/name)
assert P('ven/bin/volte_imsm_93').is_file()
scripts=[*P('sys').glob('init*.rc'),*P('sys/odm').glob('*.rc'),
 *P('sys/system/etc/init').rglob('*.rc'),*P('ven/etc/init').rglob('*.rc')]
absent=['vendor.volte_'+s for s in ('stack','ua','imcb')]
for f in scripts:
 if f.is_symlink(): continue
 for s in absent:
  assert not re.search(r'(?m)^\s*service\s+'+re.escape(s)+r'\s',f.read_text(errors='replace'))
def save(f,text):
 out=P('candidate')/f
 out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(text)
 for x in (f,out):
  subprocess.run([b/'host_init_verifier',x],check=True)
 print(f,hashlib.sha256(out.read_bytes()).hexdigest())
def remove(text,start,end):
 assert text.count(start)==1 and text.count(end)==1
 a=text.index(start)
 return text[:a]+text[text.index(end,a):]
s=odm.read_text()
new=remove(s,'on property:service.pppoe_wlan0.enable=0','service cmmb ')
new=remove(new,'on property:service.mbim.enable=0','# FPSGO FBT Game')
assert s.count('on property:')-new.count('on property:')==12
assert s.count('service ')==new.count('service ')
audio='#Audio whitelist\n    mkdir /data/misc/audio 0777 system system\n'
assert new.count(audio)==1
new=new.replace(audio,'')
assert 'service bugreport ' in new and 'keycodes 114 115 116' in new
save(odm,new)
t=lin.read_text()
assert t.strip().endswith('keycodes 114 115 116')
assert t.count('service bugreport ')==1
save(lin,t[:t.index('# bugreport is triggered')].rstrip()+'\n')
lines=ims.read_text().splitlines(True)
omit=[l for l in lines if l.split() in [[cmd,s] for s in absent for cmd in ('stop','restart')]]
assert len(omit)==15
new=''.join(l for l in lines if l not in omit)
assert new.count('stop volte_imsm_93')==4 and 'restart volte_imsm_93' in new
assert 'wait /only_for_timeout 1' in new and new.count('rm /dev/radio/')==16
save(ims,new)
print('Six SELinux checks and three init file comparisons passed')
