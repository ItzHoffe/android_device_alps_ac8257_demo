from pathlib import Path as P
import re
def copy(file,*subs):
 s=P('../r39v/'+file).read_text()
 for a,b in subs:
  assert a in s,a
  s=s.replace(a,b)
 P(file).write_text(s)
copy('build.sh',('R38.sha256','R39.sha256'),('../r38/','../r39v/'),('../r37/','../r39v/'),(' props39 >props',' >props'),('ac8257.rc;fi','ac8257.rc; source/out/host/linux-x86/bin/host_init_verifier sys/system/etc/init/yt5760b-media.rc;fi'))
copy('package.sh',('prepare39','prepare40'),('../r38/','../r39v/'))
copy('audio.sh',('Check.java','Check.java R40Projection.java ProjectionTest.java\njava -ea -cp classes ProjectionTest'),('classes/R22Audio*.class','classes/R22Audio*.class classes/R40Projection.class'))
copy('policy.sh',('../r37/','../r39v/'),('r39.cil','r40.cil'))
copy('edit.py',('/data/misc/gps','/data/gps_mnl'),('0770 gps system','0771 gps system'),('../r37/','../r39v/'),(",('vendor_property_contexts','props',None)",""))
s=P('edit.py').read_text()
s=s[:s.index(" rel='system/build.prop'")]+""" rel='system/etc/init/yt5760b-media.rc'
 put(rel,(root/rel).read_bytes()+P('project.rc').read_bytes())
 rel='system/framework/yt5760b-media.jar'
"""+s[s.index(" put(rel,P('media.jar')"):]
P('edit.py').write_text(s)
s=P('../r39v/vendor.cil').read_text()
with open('r40.cil','w') as f:
 for l in s.splitlines():
  if 'yt26_media' in l and not re.search('adau1701|audio_service|audioserver',l):
   print(l.replace('yt26_media','yt40_project'),file=f)
 for t in 'activity window bluetooth_manager wifip2p wifi power package'.split():
  print(f'(allow yt40_project {t}_service (service_manager (find)))',file=f)
 print("""(allow yt40_project system_file (file (execute execute_no_trans read open map getattr)))
(allow yt40_project self (process (fork sigchld signal sigkill)))
(allow system_server yt40_project (fd (use)))
(allow system_server yt40_project (fifo_file (getattr read write)))
(allow bluetooth yt40_project (fd (use)))
(allow bluetooth yt40_project (fifo_file (getattr write)))""",file=f)
edit=P('edit.py')
s=edit.read_text()
anchor=" put(rel,P('media.jar').read_bytes())"
assert s.count(anchor)==1
edit.write_text(s.replace(anchor,anchor+"""
 for rel,file,digest in [
  ('system/bin/yt5760b_acc','yt5760b_acc','628a34df56dd7476918ae7da0549a68e15cc6fdfab931d4f824d82d895256050'),
  ('system/framework/yt5760b-accgps.jar','gps.jar','512778c5d7c63c4b6ba7c2e742454cd879472d42e07a7d1b71c48448c38c31ee'),
  ('system/framework/yt5760b-quiet.jar','quiet.jar','b6fda53b3c2241d3e620cb0c2a89266ee487892cda61ca3c2c246438cdc241de')]:
  assert hashlib.sha256((root/rel).read_bytes()).hexdigest()==digest
  put(rel,P(file).read_bytes())"""))
p=P('build.sh')
p.write_text(p.read_text().replace('bash audio.sh','bash sleep.sh |tee sleep.log\nbash audio.sh'))
