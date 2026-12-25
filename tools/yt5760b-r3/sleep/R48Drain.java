import java.lang.reflect.Method;
import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;
import java.util.regex.Pattern;

// Android 10. Bounded by the parent even if a service stalls.
// The system power service releases this token on process death too.
public final class R48Drain {
    private Object service, token;
    private Method release;
    private long stable = -1;
    private static final Pattern IDLE = Pattern.compile(
        "(?m)^\\s*curState=(?:InactiveState|P2pDisabledState)\\s*$");

    void acquire() { acquire("YT5760B:projection-drain"); }

    private void acquire(String tag) {
        try {
            Class<?> binder=Class.forName("android.os.IBinder");
            Class<?> pm=Class.forName("android.os.IPowerManager");
            Object handle=Class.forName("android.os.ServiceManager")
                .getMethod("getService",String.class).invoke(null,"power");
            service=Class.forName("android.os.IPowerManager$Stub")
                .getMethod("asInterface",binder).invoke(null,handle);
            release=pm.getMethod("releaseWakeLock",binder,int.class);
            Object key=Class.forName("android.os.Binder").getConstructor().newInstance();
            pm.getMethod("acquireWakeLock",binder,int.class,String.class,String.class,
                    Class.forName("android.os.WorkSource"),String.class)
                .invoke(service,key,1,tag,"android",null,null);
            token=key;
        } catch (Exception e) {
            R23Quiet.log("R48 guard unavailable "+e.getClass().getName());
        }
    }

    static boolean inactive(String report) {
        return IDLE.matcher(report).find() && !report.contains("groupFormed: true");
    }

    boolean settled(String report, long ms) {
        if (!inactive(report)) {
            stable=-1;
            return false;
        }
        if (stable<0) stable=ms;
        return ms-stable>=750;
    }

    // event_count changes on repeated events even while a timed source
    // remains active. Names contain spaces, so split on the kernel tabs.
    static long[] counters(BufferedReader in) throws IOException {
        // name, active_count, event_count, wakeup_count, expire_count,
        // active_since (ms). Repeated tabs are alignment, not empty fields.
        long[] events={-1,-1,-1,0};
        String line;
        while ((line=in.readLine())!=null) {
            String[] c=line.split("\\t+");
            String name=c.length==0?"":c[0].trim();
            int i=name.equals("WLAN Timer")?0:name.equals("WLAN timeout")?1:name.equals("bt_drv")?2:-1;
            if (i<0) continue;
            if (c.length<6 || events[i]>=0) return null;
            try {
                events[i]=Long.parseLong(c[2].trim());
                long active=Long.parseLong(c[5].trim());
                if (active<0 || events[i]<0) return null;
                if (active>0) events[3]|=1L<<i;
            } catch (NumberFormatException e) { return null; }
        }
        for (long n:events) if(n<0) return null;
        return events;
    }

    private long[] last;
    private long clearSince=-1;
    boolean ready(String report,long ms,long[] events) {
        boolean idle=settled(report,ms);
        if (stable<0 || events==null) {
            last=null;
            clearSince=-1;
            return idle; // retain R48 fallback when the kernel table is unavailable
        }
        if (events[3]!=0) clearSince=-1;
        else if (clearSince<0 || !java.util.Arrays.equals(last,events)) clearSince=ms;
        last=events;
        return idle && clearSince>=0 && ms-clearSince>=1000;
    }

    static long[] sample() {
        try (BufferedReader in=new BufferedReader(new FileReader("/sys/kernel/debug/wakeup_sources"))) {
            return counters(in);
        } catch (IOException | SecurityException ignored) { return null; }
    }

    boolean bridgeReady(String group, long ms, long[] events) {
        // Cover the short alarm window after teardown without changing any
        // alarm or the RTC. A later source or a new group breaks stability.
        return ready(group,ms,events) && ms-stable>=2200;
    }

    // The usual one-second radio check can time out during repeated RX.
    // Avoid releasing the existing transition token in a late 100 ms BT hold.
    // Never extend a deadline on an event. Parent still cancels on ACC ON.
    static final long END_MS=13300;
    private long[] tailLast;
    private long tailClear=-1;
    boolean tailReady(long ms, long[] ev) {
        if (ms>=END_MS || ev==null) return true;
        if (ev[3]!=0) tailClear=-1;
        else if (tailClear<0 || !java.util.Arrays.equals(tailLast,ev)) tailClear=ms;
        tailLast=ev;
        return tailClear>=0 && ms-tailClear>=200;
    }

    private void finishRx(long start) throws InterruptedException {
        if (last==null || stable<0) return;
        long ms=(System.nanoTime()-start)/1000000L;
        if (ms-stable<2200 || ms>=END_MS) return;
        long initial=last[2];
        long[] ev=sample();
        if (ev==null || ((ev[3]&4)==0 && ev[2]==initial && (last[3]&4)==0)) return;
        do {
            ms=(System.nanoTime()-start)/1000000L;
            if (tailReady(ms,ev)) {
                R23Quiet.log("R55 RX end ms="+ms+" btDelta="+(ev==null?-1:ev[2]-initial)
                        +" deadline="+(ms>=END_MS)+" active="+(ev==null?-1:ev[3]));
                return;
            }
            Thread.sleep(Math.min(40,END_MS-ms));
            ev=sample();
        } while (true);
    }

    // R60: BT RX continued at ~8 events/s after group teardown.
    // Require two busy windows, ignore isolated events and reset on missing data.
    private long rxAt=-1, rxBase;
    private int bursts;
    private boolean requested;
    boolean needsPause(String group,long ms,long[] ev) {
        if (requested || ms>5500) return false;
        if (!inactive(group) || ev==null || ev[2]<0) {
            rxAt=-1; bursts=0; return false;
        }
        if (rxAt<0 || ev[2]<rxBase || ms-rxAt>2000 || ms<rxAt) {
            rxAt=ms; rxBase=ev[2]; bursts=0; return false;
        }
        if (ms-rxAt<900) return false;
        bursts=ev[2]-rxBase>=4 ? bursts+1 : 0;
        rxAt=ms; rxBase=ev[2];
        if (bursts<2) return false;
        requested=true;
        return true;
    }

    private void pauseRx() {
        try {
            if (!R23Quiet.asleep(R23Quiet.power())) return;
            // Existing receiver checks screen, call, audio mode, bonded single
            // peer and sink activity. It alone handles transport verification.
            String result=R23Quiet.run("/system/bin/cmd","activity","broadcast","--user","0",
                "--receiver-registered-only","--receiver-foreground","-p","com.android.bluetooth",
                "-a","org.librehu.yt5760b.A2DP_IDLE");
            R23Quiet.log("R61 persistent BT RX dispatch="+result.contains("Broadcast completed"));
        } catch(Exception e) { R23Quiet.log("R61 BT dispatch unavailable"); }
    }

    void awaitIdle() throws Exception { awaitIdle(false); }

    void awaitIdle(boolean bridge) throws Exception {
        if (token==null) return;
        long start=System.nanoTime();
        boolean slept=false;
        while (System.nanoTime()-start < (bridge?12500000000L:2400000000L)) {
            if (!R23Quiet.asleep(R23Quiet.power())) {
                if (!bridge || slept || System.nanoTime()-start>2000000000L) return;
                Thread.sleep(100);
                continue;
            }
            slept=true;
            String group=R23Quiet.run("/system/bin/dumpsys","-t","1","wifip2p");
            long[] ev=sample();
            long ms=(System.nanoTime()-start)/1000000L;
            if (bridge && needsPause(group,ms,ev)) {
                pauseRx();
                clearSince=-1;
                continue;
            }
            if (bridge ? bridgeReady(group,ms,ev) : ready(group,ms,ev)) {
                R23Quiet.log("R52 idle bridge="+bridge+" ms="+ms+" counters="+(ev!=null));
                return;
            }
            Thread.sleep(200);
        }
        if (bridge && slept) finishRx(start);
        R23Quiet.log("R55 timeout bridge="+bridge);
    }

    public static void main(String[] args) throws Exception {
        if (args.length!=1 || !"guard".equals(args[0])) return;
        R48Drain d=new R48Drain();
        try {
            d.acquire("YT5760B:standby-transition");
            if (d.token==null) return;
            java.io.FileOutputStream ready=new java.io.FileOutputStream(java.io.FileDescriptor.out);
            ready.write('R');
            ready.flush();
            d.awaitIdle(true);
        } finally { d.close(); }
    }

    // Some OFF boots have no group but keep the Bluetooth sink playing.
    // Delay autosuspend during the pause and imminent alarm processing.
    void pauseAndSettle() throws Exception {
        try {
            acquire("YT5760B:audio-transition");
            if (!R23Quiet.sinkBusy(R23Quiet.power())) return;
            String result=R23Quiet.run("/system/bin/cmd","activity","broadcast","--user","0",
                "--receiver-registered-only","--receiver-foreground","-p","com.android.bluetooth",
                "-a","org.librehu.yt5760b.A2DP_IDLE");
            R23Quiet.log("R53 sink dispatch completed="+result.contains("Broadcast completed"));
            if (token==null) return;
            long start=System.nanoTime();
            while (System.nanoTime()-start<2200000000L) {
                if (!R23Quiet.asleep(R23Quiet.power())) return;
                Thread.sleep(250);
            }
        } finally { close(); }
    }

    void close() {
        if (token==null) return;
        try { release.invoke(service,token,0); }
        catch (Exception e) { R23Quiet.log("R48 release on worker exit"); }
        token=null;
    }
}
