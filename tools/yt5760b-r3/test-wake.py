"""Exercise real polling, ACK and worker queues on a pseudo-tty. Never open board hardware."""
import os, pathlib, tempfile, subprocess, pty, select, time
root = pathlib.Path(__file__).resolve().parent
off,on,request,ack = [bytes.fromhex('5aa503'+x) for x in ('1203eb','1204ea','0510eb','0515e6')]
def run(case):
    master,slave = pty.openpty()
    source = (root/'xyauto-acc.c').read_text()
    source = source.replace('/dev/ttyS2',os.ttyname(slave)).replace('/dev/mygpio','/dev/null')
    source = source.replace('ioctl(fd, XY_ACC_STATE, &state)','(fd < 0 ? -1 : 0)')
    source = source.replace('/system/bin/input','/bin/echo')
    source = source.replace('return (int64_t)time.tv_sec', 'return (clock == CLOCK_BOOTTIME && access("resume",F_OK)==0 ? 120000 : 0) + (int64_t)time.tv_sec')
    if case=='short-write':
        source=source.replace('write(serial, standby_ack, sizeof(standby_ack))','write(serial, standby_ack, 1)')
    pathlib.Path('adapter.c').write_text(source)
    subprocess.run(['gcc','-Wall','-Werror','-I'+str(root),'adapter.c','-o','case'],check=True)
    env=os.environ.copy()
    if case=='blocked':env['MOCK_BLOCK']='1'
    p=subprocess.Popen(['./case'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
    def read(fd, seconds):
        return os.read(fd,256) if select.select([fd],[],[],seconds)[0] else b''
    try:
        assert b'gate open' in read(p.stderr.fileno(),2)
        time.sleep(.06)
        os.write(master,off+request)
        data=read(master,.5)
        expected={'blocked':b'','short-write':ack[:1]}.get(case,ack)
        assert data==expected,(case,data)
        if case=='cancel':
            os.write(master,on)
        if case in ('blocked','short-write','cancel'):
            assert not read(p.stdout.fileno(),.25)
        else:
            assert read(p.stdout.fileno(),1)==b'keyevent KEYCODE_SLEEP\n'
            if case=='resume':
                pathlib.Path('resume').touch()
            else:
                os.write(master,on+on)
            assert read(p.stdout.fileno(),1.5)==b'keyevent KEYCODE_WAKEUP\n'
            assert not read(p.stdout.fileno(),.15)
            lines=b''
            end=time.monotonic()+.4
            while b'gate open' not in lines and time.monotonic()<end:
                lines+=read(p.stderr.fileno(),.05)
            assert b'gate open' in lines,(case,lines)
        assert not read(master,.1)
        print(case,'PASS')
    finally:
        p.terminate()
        p.wait()
        os.close(master)
        os.close(slave)
        pathlib.Path('resume').unlink(missing_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    for name in ['blocked','short-write','cancel','resume','repeated-on']:
        run(name)
