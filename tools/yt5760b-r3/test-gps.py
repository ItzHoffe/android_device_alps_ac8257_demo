"""Mock the app receiver, Android command and UART. No hardware."""
import os, pathlib, tempfile, subprocess, pty, select, time
root=pathlib.Path(__file__).resolve().parent
off,on,request,ack=[bytes.fromhex('5aa503'+x) for x in ('1203eb','1204ea','0510eb','0515e6')]
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    master,slave=pty.openpty()
    src=(root/'xyauto-acc.c').read_text().replace('/dev/ttyS2',os.ttyname(slave))
    src=src.replace('/dev/mygpio','/dev/null').replace('ioctl(fd, XY_ACC_STATE, &state)','(fd < 0 ? -1 : 0)')
    src=src.replace('/system/bin/sh','/bin/sh').replace('/system/bin/input','/bin/true').replace('/system/bin/cmd','./cmd')
    src=src.replace("/system/bin/app_process","./gps")
    pathlib.Path('adapter.c').write_text(src)
    subprocess.run(['gcc','-Wall','-Werror','-I'+str(root),'adapter.c','-o','adapter'],check=True)
    for name,body in [('cmd','echo "$@" >> events'),('dumpsys','touch checked; test ! -f slow || sleep 1; test ! -f present || printf "  xy.android.acc.off:\\n  Filter org.librehu.headunit/10093\\n"')]:
        pathlib.Path(name).write_text('#!/bin/sh\n'+body+'\n')
        os.chmod(name,0o755)
    prefix='activity broadcast --user 0 --receiver-registered-only --receiver-foreground -p org.librehu.headunit -a xy.android.acc.'
    def events():
        return pathlib.Path('events').read_text().splitlines() if os.path.exists('events') else []
    def wait_for(pred,t):
        end=time.monotonic()+t
        while not pred() and time.monotonic()<end:
            time.sleep(.025)
        assert pred(), events()

    pathlib.Path('gps').write_text('''#!/bin/sh
test ! -f delay || sleep 1
printf R
test "$(dd bs=1 count=1 2>/dev/null)" = A || exit 0
echo pause >>events
cat >/dev/null
echo resume >>events
''')
    os.chmod('gps',0o755)
    p=subprocess.Popen(['./adapter'],env=dict(os.environ,PATH=tmp+':'+os.environ['PATH']),stderr=subprocess.PIPE)
    try:
        assert b'gate open' in p.stderr.readline()
        os.write(master,off+on)
        time.sleep(2)
        assert not events()
        pathlib.Path('delay').touch()
        os.write(master,off+request)
        assert select.select([master],[],[],.45)[0] and os.read(master,128)==ack
        time.sleep(.65)
        os.write(master,on)
        time.sleep(1.3)
        assert not events()
        os.unlink('delay')
        os.write(master,off+off)
        time.sleep(7)
        assert not events(), events()
        os.write(master,request)
        assert select.select([master],[],[],.45)[0] and os.read(master,128)==ack
        wait_for(lambda:events()==['pause'],4)
        os.write(master,on+on)
        wait_for(lambda:events()==['pause','resume'],2)
        os.write(master,off+request)
        assert select.select([master],[],[],.45)[0] and os.read(master,128)==ack
        wait_for(lambda:len(events())==3,4)
        p.terminate();p.wait()
        wait_for(lambda:events()==['pause','resume']*2,2)
        print('GPS lease, rapid ON, stale permit, duplicate edges, ACK, adapter death PASS')
    finally:
        p.terminate();p.wait();os.close(master);os.close(slave)
