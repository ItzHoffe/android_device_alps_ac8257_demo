"""Run the actual adapter with a mock GPS-ready-gated MCU and no hardware."""
import os, pathlib, pty, select, subprocess, tempfile, time, termios
root = pathlib.Path(__file__).resolve().parent
def receive(fd, timeout):
    return os.read(fd if isinstance(fd,int) else fd.fileno(), 128) if select.select([fd], [], [], timeout)[0] else b''
def check(case):
    master, slave = pty.openpty()
    src = (root/'xyauto-acc.c').read_text().replace('/dev/ttyS2', os.ttyname(slave))
    src = src.replace('/dev/mygpio','/dev/null').replace('/system/bin/input','/bin/echo')
    src = src.replace('ioctl(fd, XY_ACC_STATE, &state)','(fd < 0 ? -1 : 0)')
    src = src.replace('last_input + 2000','last_input + 150')
    if case == 'read-only':
        src = src.replace('O_RDWR | O_NONBLOCK', 'O_RDONLY | O_NONBLOCK')
    if case == 'partial':
        src = src.replace('write(serial, gps_ready, sizeof(gps_ready))','write(serial, gps_ready, 2)')
    pathlib.Path('mock.c').write_text(src)
    subprocess.run(['gcc','-Wall','-Werror','-I'+str(root),'mock.c','-o','mock'],check=True)
    env = os.environ.copy()
    if case == 'blocked':
        env['MOCK_BLOCK']='1'
    p = subprocess.Popen(['./mock'],stderr=subprocess.PIPE,stdout=subprocess.PIPE,env=env)
    try:
        assert b'gate open' in receive(p.stderr, 2)
        time.sleep(.06)
        flags = termios.tcgetattr(slave)
        assert flags[4:6] == [termios.B115200]*2
        assert flags[2] & termios.CSIZE == termios.CS8
        assert not flags[2] & (termios.PARENB|termios.CSTOPB|termios.CRTSCTS)
        if case == 'active':
            os.write(master,bytes.fromhex('5aa5031204ea'))
        ready = bytes.fromhex('5aa502649c')
        assert sum(ready[3:])%256 == 0
        assert receive(master,1.1) == {'silent':ready, 'partial':ready[:2]}.get(case,b'')
        assert not receive(master,.65)
        assert not receive(p.stdout,0)
        if case == 'silent':
            os.write(master,bytes.fromhex('5aa5031203eb5aa5030510eb'))
            assert receive(master,.5) == bytes.fromhex('5aa5030515e6')
            assert receive(p.stdout,1) == b'keyevent KEYCODE_SLEEP\n'
            os.write(master,bytes.fromhex('5aa5031204ea'))
            assert receive(p.stdout,1) == b'keyevent KEYCODE_WAKEUP\n'
        assert p.poll() is None
        print(case,'PASS')
    finally:
        p.terminate()
        p.wait()
        os.close(master)
        os.close(slave)
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    for name in ['silent','active','partial','blocked','read-only']:
        check(name)
