import os,pty,tempfile,pathlib,subprocess,time,select
root=pathlib.Path(__file__).parent.resolve()
off,on,request,ack=[bytes.fromhex('5aa503'+x) for x in ('1203eb','1204ea','0510eb','0515e6')]
with tempfile.TemporaryDirectory() as tmp:
 os.chdir(tmp)
 m,s=pty.openpty()
 src=(root/'xyauto-acc.c').read_text().replace('/dev/ttyS2',os.ttyname(s)).replace('/dev/mygpio','/dev/null').replace('ioctl(fd, XY_ACC_STATE, &state)','(fd < 0 ? -1 : 0)').replace('/system/bin/input','/bin/true').replace('/system/bin/app_process64','./quiet').replace('return (int64_t)time.tv_sec','return (clock==CLOCK_BOOTTIME && access("resume",F_OK)==0 ? 9000:0)+(int64_t)time.tv_sec')
 pathlib.Path('adapter.c').write_text(src)
 subprocess.run(['gcc','-Wall','-Werror','-I'+str(root),'adapter.c','-o','adapter'],check=True)
 pathlib.Path('quiet').write_text('#!/bin/sh\necho "$@" >> calls\nsleep 1\necho stale >> calls\n')
 os.chmod('quiet',0o755)
 p=subprocess.Popen(['./adapter'],stderr=subprocess.PIPE)
 try:
  assert b'gate open' in p.stderr.readline()
  time.sleep(.15)
  def standby():
   os.write(m,off+request)
   assert select.select([m],[],[],1)[0] and os.read(m,128)==ack
  def calls():return pathlib.Path('calls').read_text().splitlines() if os.path.exists('calls') else []
  standby();time.sleep(.35);os.write(m,on);time.sleep(2.1);assert not calls()
  for i in (1,2):
   standby()
   until=time.monotonic()+3
   while len(calls())<i and time.monotonic()<until:time.sleep(.02)
   assert calls()==['/system/bin R23Quiet first']*i,calls()
   if i==1:os.write(m,on)
   else:pathlib.Path('resume').touch()
   time.sleep(1.3)
   assert len(calls())==i,calls()
  print("PASS R23 delayed check, fast cancellation, in-flight child cancellation on ON and kernel resume")
 finally:
  p.terminate();p.wait();os.close(m);os.close(s)
