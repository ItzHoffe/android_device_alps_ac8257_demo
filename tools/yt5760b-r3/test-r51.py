"""Simulate guard readiness, stalled JVM, cancellation and parent deadline."""
import os,pty,tempfile,pathlib,subprocess,time,select
root=pathlib.Path(__file__).parent.resolve()
off,on,request,ack=[bytes.fromhex('5aa503'+x) for x in ('1203eb','1204ea','0510eb','0515e6')]
with tempfile.TemporaryDirectory() as tmp:
 os.chdir(tmp)
 m,s=pty.openpty()
 src=(root/'xyauto-acc.c').read_text().replace('/dev/ttyS2',os.ttyname(s)).replace('/dev/mygpio','/dev/null').replace('ioctl(fd, XY_ACC_STATE, &state)','(fd < 0 ? -1 : 0)').replace('/system/bin/input','/bin/echo')
 pathlib.Path('adapter.c').write_text(src)
 pathlib.Path('projection.h').write_text((root/'projection.h').read_text().replace('/system/bin/app_process64','./guard'))
 subprocess.run(['gcc','-Wall','-Werror','-I'+str(root),'adapter.c','-o','adapter'],check=True)
 pathlib.Path('guard').write_text("""#!/bin/sh
test "$2" = R48Drain && test "$3" = guard || exit 1
echo $$ > pid
test -e stall && sleep 4
sleep .2
printf R
sleep 12
echo late > leak
""")
 os.chmod('guard',0o755)
 p=subprocess.Popen(['./adapter'],stderr=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
 def expect(fd,b,timeout):
  assert select.select([fd],[],[],timeout)[0] and os.read(fd,256)==b
 def start():
  t=time.monotonic()
  os.write(m,off+request)
  expect(m,ack,.5)
  return t
 def gone():
  time.sleep(.65)
  assert not pathlib.Path('/proc/'+pathlib.Path('pid').read_text().strip()).exists()
 try:
  assert b'gate open' in p.stderr.readline()
  time.sleep(.1)
  start();time.sleep(.07);os.write(m,on);gone()
  assert not select.select([p.stdout],[],[],.1)[0]
  t=start();expect(p.stdout.fileno(),b'keyevent KEYCODE_SLEEP\n',1)
  assert time.monotonic()-t>=.2
  os.write(m,on);expect(p.stdout.fileno(),b'keyevent KEYCODE_WAKEUP\n',1);gone()
  pathlib.Path('stall').touch()
  t=start();expect(p.stdout.fileno(),b'keyevent KEYCODE_SLEEP\n',1.8)
  assert time.monotonic()-t>=.9
  os.write(m,on);expect(p.stdout.fileno(),b'keyevent KEYCODE_WAKEUP\n',1);gone()
  pathlib.Path('stall').unlink()
  start();expect(p.stdout.fileno(),b'keyevent KEYCODE_SLEEP\n',1)
  time.sleep(10.3);gone()
  assert not pathlib.Path('leak').exists()
  print('R51 PASS ACK, readiness before sleep, rapid reversal, startup timeout and hard cleanup')
 finally:
  p.terminate();p.wait();os.close(m);os.close(s)
