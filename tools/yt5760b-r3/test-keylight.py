import os,pty,subprocess,select,time,pathlib,tempfile
s=pathlib.Path.cwd()
with tempfile.TemporaryDirectory() as td:
 os.chdir(td)
 master,slave=pty.openpty()
 c=(s/'xyauto-acc.c').read_text().replace('/dev/ttyS2',os.ttyname(slave)).replace('/dev/mygpio','/dev/null').replace('ioctl(fd, XY_ACC_STATE, &state)','(fd < 0 ? -1 : 0)').replace('/system/bin/input','/bin/echo')
 pathlib.Path('light.h').write_text((s/'light.h').read_text().replace('/system/bin/sh','/bin/sh').replace('dumpsys power','cat power'))
 pathlib.Path('mock.c').write_text(c)
 subprocess.run(['gcc','-Wall','-Werror','-I'+str(s),'mock.c','-o','mock'],check=True)
 power=pathlib.Path('power')
 power.write_text('Display Power: state=OFF\n')
 p=subprocess.Popen(['./mock'],stderr=subprocess.PIPE,stdout=subprocess.PIPE)
 def rx(t):
  return os.read(master,128) if select.select([master],[],[],t)[0] else b''
 def key(n):
  return bytes.fromhex('5aa5080b01fff00003649e' if n else '5aa5080b0100000001648f')
 off,on,req,ack=[bytes.fromhex('5aa503'+x) for x in ('1203eb','1204ea','0510eb','0515e6')]
 try:
  assert b'gate open' in p.stderr.readline()
  assert rx(3)==bytes.fromhex('5aa502649c')
  assert rx(1.7)==b''
  power.write_text('Display Power: state=ON\n')
  assert rx(4)==key(100)
  lamp=bytes.fromhex('5aa5031201ed')
  os.write(master,lamp+lamp)
  assert rx(4)==key(100)
  os.write(master,lamp)
  assert not rx(3.2)
  os.write(master,off)
  assert rx(1.5)==key(0)
  os.write(master,on)
  assert rx(4)==key(100)
  os.write(master,off+req)
  assert rx(.5)==ack
  assert not rx(1)
  os.write(master,on)
  time.sleep(1)
  os.write(master,off)
  assert not rx(3.2)
  print('PASS dark display, boot, factory yellow, duplicate edge suppression, black on OFF, ACC wake, standby ACK priority, OFF cancels pending ON')
 finally:
  p.terminate()
  print(p.communicate(timeout=2)[1][-280:])
