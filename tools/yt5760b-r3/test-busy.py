"""Mock Android readiness and noisy serial traffic. No physical device access."""
import os,pty,tempfile,pathlib,subprocess,select,time
root=pathlib.Path(__file__).resolve().parent
def test(mode):
    master,slave=pty.openpty()
    source=(root/'xyauto-acc.c').read_text()
    source=source.replace('#ifdef __ANDROID__','#if 1').replace('#include <sys/system_properties.h>', """
#define PROP_VALUE_MAX 92
static int __system_property_get(const char *key,char *buf){
    if(strcmp(key,"sys.boot_completed")) abort();
    strcpy(buf,getenv("READY"));
    return strlen(buf);
}""")
    source=source.replace('/dev/ttyS2',os.ttyname(slave)).replace('/dev/mygpio','/dev/null')
    source=source.replace('ioctl(fd, XY_ACC_STATE, &state)','(fd < 0 ? -1 : 0)')
    source=source.replace('/system/bin/input','/no-such-input' if mode=='missing-input' else '/bin/echo').replace('/sys/fs/selinux/enforce','./mode')
    pathlib.Path('mode').write_text('1' if mode=='enforcing' else '0')
    pathlib.Path('mock.c').write_text(source)
    subprocess.run(['gcc','-I'+str(root),'-Wall','-Werror','mock.c','-o','mock'],check=True)
    env=dict(os.environ,READY='0' if mode=='booting' else '1')
    p=subprocess.Popen(['./mock'],stderr=subprocess.PIPE,stdout=subprocess.PIPE,env=env)
    try:
        assert b'gate open' in p.stderr.readline()
        time.sleep(.07)
        os.write(master,bytes.fromhex('5aa5031203eb5aa5030510eb'))
        deadline=time.monotonic()+.72
        while time.monotonic()<deadline:
            os.write(master,bytes.fromhex('5aa5031201ed'))
            time.sleep(.004)
        os.write(master,bytes.fromhex('5aa5031204ea'))
        time.sleep(.25)
        data=os.read(master,128) if select.select([master],[],[],0)[0] else b''
        cmds=os.read(p.stdout.fileno(),256) if select.select([p.stdout],[],[],0)[0] else b''
        print(mode,data.hex(),cmds)
        if mode in ('ready','enforcing'):
            assert data==bytes.fromhex('5aa5030515e6')
            assert cmds==b'keyevent KEYCODE_SLEEP\nkeyevent KEYCODE_WAKEUP\n'
        else:
            assert not data and not cmds
    finally:
        p.terminate();p.wait();os.close(master);os.close(slave)
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    for mode in ('booting','missing-input','enforcing','ready'):
        test(mode)
