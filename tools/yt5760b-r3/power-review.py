"""Host-only recorder. No device action unless --capture SERIAL is explicitly supplied."""
import argparse,datetime,pathlib,re,subprocess,time
P=pathlib.Path(__file__).resolve().parent
def replay(path):
    s=path.read_text(errors='replace')
    for section in re.split(r'(?m)^(?=\d{4}-\d\d-\d\dT)',s):
        boot=re.search(r'(?m)^([a-f0-9-]{36})\n([\d.]+) ',section)
        lock=re.search(r"mPowerKeyWakeLock' ACQ=-(\d+)s(\d+)ms",section)
        if lock and boot:
            print(boot[1][:8],boot[2],f'{lock[1]}.{int(lock[2]):03d}s', 'awake' if 'mWakefulness=Awake' in section else 'unknown')
probe=r"""cat /proc/sys/kernel/random/boot_id /proc/uptime
cat /sys/kernel/wakeup_reasons/last_resume_reason
grep '^2:' /proc/tty/driver/serial
dmesg | grep -Ei 'yt5760b-acc:|pwrkey_int_handler|EINT 144|Restarting system|Kernel panic|long-press reset' | tail -22
dumpsys -t 1 power | grep -E 'mWakefulness=|mPowerKeyWakeLock|Display Power: state'
dumpsys -t 1 input | grep -Ei 'KeyDowns:|KEYCODE_POWER|KeyDowns =|keyCode=26[, ]' | head -12
logcat -b system -b events -d -t 500 -v monotonic -s ShutdownThread PowerManagerService PhoneWindowManager Watchdog sysui_multi_action 2>/dev/null | grep -Ei 'shutdown|reboot|power key|watchdog' | tail -12
"""
def analyze(lines):
    down={}
    boot=None
    for line in lines:
        label=line.strip().split()[-1:] or ['']
        boundary=label[0]
        if boundary in ('GAP','START') or re.fullmatch('[a-f0-9-]{36}',boundary):
            for dev in down: yield f'{dev} missing release across recording gap (unknown)'
            down.clear()
            boot=boundary[:8] if len(boundary)==36 else None
            continue
        m=re.search(r'\[\s*([0-9.]+)\]\s+(/dev/input/event\d+):\s+EV_KEY\s+KEY_POWER\s+(UP|DOWN|REPEAT)\b',line)
        if not m or not boot:continue
        t,dev,edge=m.groups()
        if edge=='DOWN':down.setdefault(dev,float(t))
        elif edge=='UP':
            start=down.pop(dev,None)
            if start is None or float(t)<start:yield f'{boot} {dev} release without observed press'
            else:yield f'{boot} {dev} paired {float(t)-start:.3f}s'
    for dev in down:yield f'{dev} incomplete at end of recording (unknown)'

def keys(dev,end,path):
    import threading
    with path.open('x',buffering=1) as log:
        def mark(s):print(datetime.datetime.now().isoformat(),s,file=log)
        while time.monotonic()<end:
            remaining=max(1,int(end-time.monotonic()))
            mark('START')
            try:
                with subprocess.Popen(dev,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,errors='replace') as p:
                    timer=threading.Timer(remaining+1,p.kill)
                    timer.start()
                    try:
                        p.stdin.write(f"cat /proc/sys/kernel/random/boot_id; timeout {remaining} getevent -lt\n")
                        p.stdin.close()
                        for line in p.stdout:
                            if re.fullmatch('[a-f0-9-]{36}',line.strip()) or re.search(r'EV_KEY\s+KEY_POWER\s+',line):
                                mark(line.strip())
                        p.wait(timeout=2)
                    except (OSError,subprocess.TimeoutExpired):
                        p.kill()
                    finally:
                        timer.cancel()
            finally:
                mark('GAP')
            time.sleep(.4)
def capture(serial,adb):
    import threading
    # Reconnect after USB sleep. No input injection or wake commands.
    dev=[adb,'-s',serial,'shell','-T','-e','none','su 0 sh']
    end=time.monotonic()+360
    path=P/('power-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.log')
    with path.open('x',buffering=1) as log:
        print(path)
        threading.Thread(target=keys,args=(dev,end,path.with_suffix(".keys")),daemon=False).start()
        while time.monotonic()<end:
            print(datetime.datetime.now().isoformat(),file=log)
            try:
                r=subprocess.run(dev,input=probe,text=True,errors='replace',stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=4)
                print(r.stdout if r.returncode==0 else 'no sample',file=log)
            except subprocess.TimeoutExpired:
                print('timeout',file=log)
            time.sleep(.65)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--capture',metavar='SERIAL')
    a.add_argument('--adb',default='C:/platform-tools/adb.exe')
    a.add_argument('--replay',type=pathlib.Path,help='saved power log or .keys recording')
    args=a.parse_args()
    if args.capture:capture(args.capture,args.adb)
    elif not args.replay:a.error('provide --replay LOG or --capture SERIAL')
    elif args.replay.suffix=='.keys':
        for entry in analyze(args.replay.read_text().splitlines()):print(entry)
    else:replay(args.replay)
