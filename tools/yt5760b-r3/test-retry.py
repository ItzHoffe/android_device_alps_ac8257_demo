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
    p=subprocess.Popen(['./adapter'],env=dict(os.environ,PATH=tmp+':'+os.environ['PATH']),stderr=subprocess.PIPE)
    try:
        assert b'gate open' in p.stderr.readline()
        pathlib.Path('present').touch()
        pathlib.Path('cmd').write_text("""#!/bin/sh
echo "$@" >> attempts
if [ ! -e first ]; then touch first; exit 1; fi
if [ -e permanent ]; then exit 1; fi
echo "$@" >> events
""")
        def attempts():
            return pathlib.Path('attempts').read_text().splitlines() if os.path.exists('attempts') else []
        os.write(master,off+off)
        wait_for(lambda:len(events())==1,5)
        assert events()==[prefix+'off'] and attempts()==[prefix+'off']*2
        os.unlink('first')
        os.write(master,on+on)
        wait_for(lambda:len(events())==2,4)
        assert events()==[prefix+'off',prefix+'on'] and attempts()==[prefix+'off']*2+[prefix+'on']*2
        pathlib.Path('permanent').touch()
        os.write(master,off)
        wait_for(lambda:len(attempts())==7,7)
        time.sleep(2)
        assert len(attempts())==7, attempts()
        os.unlink('permanent')
        os.write(master,on)
        time.sleep(1.6)
        assert not any(x.endswith('off') for x in attempts()[7:])
        print('Transient OFF/ON errors, duplicates and retry limit PASS')
    finally:
        p.terminate();p.wait();os.close(master);os.close(slave)
