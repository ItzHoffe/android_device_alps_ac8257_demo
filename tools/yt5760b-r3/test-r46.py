import os,pty,tempfile,pathlib,subprocess,time,select
root=pathlib.Path(__file__).parent.resolve()
off,on,request,ack=[bytes.fromhex('5aa503'+x) for x in ('1203eb','1204ea','0510eb','0515e6')]
with tempfile.TemporaryDirectory() as tmp:
 os.chdir(tmp)
 m,s=pty.openpty()
 src=(root/'xyauto-acc.c').read_text().replace('/dev/ttyS2',os.ttyname(s)).replace('/dev/mygpio','/dev/null').replace('ioctl(fd, XY_ACC_STATE, &state)','(fd < 0 ? -1 : 0)').replace('/system/bin/input','/bin/true').replace('/system/bin/app_process64','./quiet').replace('return (int64_t)time.tv_sec','return (clock==CLOCK_BOOTTIME && access("resume",F_OK)==0 ? 9000:0)+(int64_t)time.tv_sec')
 pathlib.Path('projection.h').write_text((root/'projection.h').read_text().replace('/system/bin/app_process64','./quiet'))
 pathlib.Path('adapter.c').write_text(src)
 subprocess.run(['gcc','-Wall','-Werror','-I'+str(root),'adapter.c','-o','adapter'],check=True)
 pathlib.Path('quiet').write_text("""#!/bin/sh
if [ "$LD_LIBRARY_PATH" != /system/lib64/yt5760b_acc ]; then exit 90; fi
echo "$2 $3" >> calls
case "$2 $3" in
 "R23Quiet first") if test -f boot; then exit 26; fi; exit 25;;
 "R46Session off") if test -f slow; then sleep 3; echo stale >> calls; fi;;
 "R46Session on") if test -f retry; then mv retry tried; exit 3; fi;;
esac
""")
 os.chmod('quiet',0o755)
 p=subprocess.Popen(['./adapter'],stderr=subprocess.PIPE)
 try:
  assert b'gate open' in p.stderr.readline()
  time.sleep(.15)
  def standby():
   os.write(m,off+request)
   assert select.select([m],[],[],1)[0] and os.read(m,128)==ack
  def calls():return pathlib.Path('calls').read_text().splitlines() if os.path.exists('calls') else []
  def wait_for(what, count, timeout=5):
   until=time.monotonic()+timeout
   while calls().count(what)<count and time.monotonic()<until:time.sleep(.04)
   assert calls().count(what)==count,calls()
  # A real stop, duplicate ON and an Android wake that isn't ready yet.
  pathlib.Path('retry').touch()
  standby();wait_for("R46Session off",1)
  time.sleep(.65);os.write(m,on+on)
  wait_for("R46Session on",2,8)
  time.sleep(.7)
  pathlib.Path('boot').touch()
  standby();wait_for("R46Session off-boot",1)
  time.sleep(.65);os.write(m,on)
  wait_for("R46Session on",3)
  time.sleep(.7);os.unlink("boot")
  # Cancel an in-flight stop. ON must rearm, no stale OFF may finish.
  pathlib.Path('slow').touch()
  standby();wait_for("R46Session off",2);os.write(m,on)
  wait_for("R46Session on",4)
  time.sleep(2)
  assert calls().count("R46Session on")==4 and "stale" not in calls(),calls()
  print("R46 PASS targeted OFF, duplicate ON, wake retry and in-flight cancellation")
 finally:
  p.terminate();p.wait();os.close(m);os.close(s)
