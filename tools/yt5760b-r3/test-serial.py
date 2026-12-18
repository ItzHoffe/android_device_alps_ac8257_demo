import os,pty,subprocess,select,time,pathlib,sys
s=pathlib.Path(__file__).resolve().parent
import tempfile
scratch=tempfile.TemporaryDirectory()
os.chdir(scratch.name)
for k in ['acc-suspend']:
    master,slave=pty.openpty()
    path=os.ttyname(slave)
    c=(s/'xyauto-acc.c').read_text().replace('/dev/ttyS2',path).replace('/dev/mygpio','/dev/null').replace('ioctl(fd, XY_ACC_STATE, &state)','(fd < 0 ? -1 : 0)').replace('/system/bin/input','/bin/echo').replace('/sys/class/leds/button-backlight/brightness','/dev/null')
    pathlib.Path('mock.c').write_text(c)
    subprocess.run(['gcc','-Wall','-Werror','-I'+str(s),'mock.c','-o','mock'],check=True)
    p=subprocess.Popen(['./mock'],stderr=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        assert b'gate open' in p.stderr.readline()
        time.sleep(.08)
        off,on,req,ack=[bytes.fromhex('5aa503'+x) for x in ('1203eb','1204ea','0510eb','0515e6')]
        def send(b,want=b''):
            os.write(master,b)
            result=os.read(master,128) if select.select([master],[],[],.15)[0] else b''
            assert result==want,(k,result,want)
        send(req)
        send(off+req+on)
        send(off+req[:-1]+b'\xff')
        send(req+req,b'' if k=='bezel-led' else ack)
        send(req)
        time.sleep(.55)
        send(on)
        time.sleep(.65)
        if k=='acc-suspend':
            assert select.select([p.stdout],[],[],1)[0]
            assert os.read(p.stdout.fileno(),100)==b'keyevent KEYCODE_SLEEP\nkeyevent KEYCODE_WAKEUP\n'
        print(k,'mock serial OK')
    finally:
        p.terminate();p.wait();os.close(master);os.close(slave)
