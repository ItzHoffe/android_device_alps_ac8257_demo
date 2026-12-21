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
    source=source.replace('/sys/kernel/wakeup_reasons/last_resume_reason','reason').replace('/dev/input/event','mock-event')
    correct='164 pmic-eint\n'
    reasons={'first':correct+'228 ttyS2\n','delayed':'','delayed-off':'','too-late':'','other':'18 SPM\n','similar':'1164 pmic-eint\n','suffix':'164 pmic-eint-x\n','abort':'Abort: 164 pmic-eint\n','only':correct,'saved':'18 SPM\n'+correct}
    reasons.update({'ccif':'18 SPM\n199 CCIF_AP_DATA\n','ccif0':'208 CCIF0_AP\n',
                    'late-pmic':'18 SPM\n','mixed':'199 CCIF_AP_DATA\n164 pmic-eint\n',
                    'rapid-on':'18 SPM\n','unknown':'18 SPM\n228 ttyS2\n',
                    'repeat-bg':'18 SPM\n'})
    source=source.replace('? 120000 : 0','? (access("again",F_OK)==0 ? 240000 : 120000) : 0')
    pathlib.Path('reason').write_text(reasons[case])
    if case=='short-write':
        source=source.replace('write(serial, standby_ack, sizeof(standby_ack))','write(serial, standby_ack, 1)')
    if case=='short-wake':
        source=source.replace('write(fd,frame,len)','write(fd,frame,1)')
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
            if True:
                pathlib.Path('resume').touch()
            else:
                os.write(master,on+on)
            if case in ('other','ccif','ccif0','late-pmic','rapid-on','repeat-bg'):
                os.write(master,b'\x00')
                if case=='late-pmic':
                    assert not read(p.stdout.fileno(),.15)
                    pathlib.Path('reason').write_text('18 SPM\n'+correct)
                else:
                    assert not read(p.stdout.fileno(),.12 if case=='rapid-on' else 1.1)
                    if case=='repeat-bg':
                        pathlib.Path('again').touch()
                        os.write(master,b'\x00')
                        assert not read(p.stdout.fileno(),1.1)
                    os.write(master,request)
                    assert not read(master,.1)
                    os.write(master,on+on)
                    assert read(p.stdout.fileno(),1)==b'keyevent KEYCODE_WAKEUP\n'
                    assert not read(p.stdout.fileno(),.2)
                    assert not read(master,.1)
                    print(case,'standby retained, real ON wins PASS')
                    return
            assert read(p.stdout.fileno(),1.5)==b'keyevent KEYCODE_WAKEUP\n'

            if case in ('delayed','delayed-off','too-late'):
                if case=='delayed-off':os.write(master,off)
                time.sleep(.8 if case=='too-late' else .12)
                pathlib.Path('reason').write_text('18 SPM\n'+correct)
            if case in ('unknown','similar','suffix','abort','delayed-off','too-late'):
                assert not read(master,.85),case
                print(case,'PASS')
                return
            hello=bytes.fromhex('5aa50254ac')
            gps=bytes.fromhex('5aa502649c')
            query=bytes.fromhex('5aa503120de1')
            reply=bytes.fromhex('5aa5030517e4')
            if case=='short-wake':
                assert read(master,1)==hello[:1]
                assert not read(master,.75)
                return
            assert read(master,1)==hello
            if case=='cancel-wake':
                os.write(master,off)
                assert not read(master,.7)
                return
            if case=='query':
                os.write(master,query[:3]);time.sleep(.02);os.write(master,query[3:]+query)
                assert read(master,.3)==reply
            if case=='corrupt':
                os.write(master,query[:-1]+b'\x00')
            if case=='repeat':
                os.write(master,on+on)
            assert read(master,.85)==gps
            if case=='query': os.write(master,query)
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
    for name in ['first','delayed','delayed-off','too-late','other','similar','suffix','abort','only','saved','ccif','ccif0','late-pmic','mixed','rapid-on','unknown','repeat-bg']:
        run(name)
