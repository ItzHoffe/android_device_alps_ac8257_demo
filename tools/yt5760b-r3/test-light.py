import os,pty,subprocess,select,time,pathlib,tempfile
s=pathlib.Path.cwd()
with tempfile.TemporaryDirectory() as td:
 os.chdir(td)
 master,slave=pty.openpty()
 mock=pathlib.Path('cmd').resolve()
 mock.write_text('#!/bin/sh\necho "$@" >>events\n')
 mock.chmod(0o700)
 c=(s/'xyauto-acc.c').read_text().replace('/dev/ttyS2',os.ttyname(slave)).replace('/dev/mygpio','/dev/null').replace('ioctl(fd, XY_ACC_STATE, &state)','(fd < 0 ? -1 : 0)').replace('/system/bin/input','/bin/echo')
 pathlib.Path('light.h').write_text((s/'light.h').read_text().replace('/system/bin/cmd',str(mock)))
 pathlib.Path('mock.c').write_text(c)
 subprocess.run(['gcc','-Wall','-Werror','-I'+str(s),'mock.c','-o','mock'],check=True)
 p=subprocess.Popen(['./mock'],stderr=subprocess.PIPE,stdout=subprocess.PIPE)
 try:
  assert b'gate open' in p.stderr.readline()
  time.sleep(.1)
  a,b=[bytes.fromhex('5aa50312'+x) for x in ('01ed','02ec')]
  os.write(master,b[:-1]+b'\0'+a[:4])
  time.sleep(.02)
  os.write(master,a[4:]+a)
  time.sleep(1.9)
  os.write(master,b+b)
  time.sleep(1.9)
  assert p.poll() is None
  assert not select.select([master],[],[],.01)[0]
  lines=pathlib.Path('events').read_text().splitlines()
  assert len(lines)==4, lines
  for i in [0,1]:
   assert lines[2*i]=='settings --user 0 put system Headlamp '+str(i)
   assert lines[2*i+1].endswith('xy.xygala.lamplet --ei lamplet_state '+str(i))
 finally:
  p.terminate()
  log=p.communicate(timeout=2)[1]
  assert b'touch gate' not in log and b'standby' not in log, log
 print('PASS split OFF, repeated ON, corrupt frames, Android command order, no MCU writes or touch gate transitions')
