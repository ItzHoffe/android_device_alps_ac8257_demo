import java.lang.reflect.Method;
import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;
import java.util.regex.Pattern;

// Android 10. Run only inside the seven-second, killable OFF worker.
// The system power service releases this token on process death too.
final class R48Drain {
    private Object service, token;
    private Method release;
    private long stable = -1;
    private static final Pattern IDLE = Pattern.compile(
        "(?m)^\\s*curState=(?:InactiveState|P2pDisabledState)\\s*$");

    void acquire() {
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
                .invoke(service,key,1,"YT5760B:projection-drain","android",null,null);
            token=key;
        } catch (Exception e) {
            R23Quiet.log("R48 guard unavailable "+e.getClass().getName());
        }
    }

    boolean settled(String report, long ms) {
        if (!IDLE.matcher(report).find() || report.contains("groupFormed: true")) {
            stable=-1;
            return false;
        }
        if (stable<0) stable=ms;
        return ms-stable>=750;
    }

    // event_count changes on repeated events even while a timed source
    // remains active. Names contain spaces, so split on the kernel tabs.
    static long[] counters(BufferedReader in) throws IOException {
        long[] events={-1,-1,-1};
        String line;
        while ((line=in.readLine())!=null) {
            String[] c=line.split("\\t+");
            if (c.length<3) continue;
            String name=c[0].trim();
            int index=name.equals("WLAN Timer")?0:name.equals("WLAN timeout")?1:name.equals("bt_drv")?2:-1;
            if (index<0) continue;
            try { events[index]=Long.parseLong(c[2].trim()); }
            catch (NumberFormatException e) { return null; }
        }
        for (long n:events) if(n<0) return null;
        return events;
    }

    private long[] last;
    private long wifiSince, btSince;
    private boolean btEvent;

    boolean ready(String report,long ms,long[] events) {
        boolean idle=settled(report,ms);
        if (stable<0 || events==null) {
            last=null;
            btEvent=false;
            return idle; // retain R48 group checks when debugfs is unavailable
        }
        if (last==null || events[0]!=last[0] || events[1]!=last[1]) wifiSince=ms;
        if (last==null || events[2]!=last[2]) {
            btSince=ms;
            btEvent=last!=null;
        }
        last=events;
        // Allow one observed ~2 s BT maintenance interval when there is no
        // event. Release between bursts without suppressing any wake source.
        return idle && ms-wifiSince>=450 && ms-btSince>=250
                && (btEvent || ms-stable>=2300);
    }

    void awaitIdle() throws Exception {
        if (token==null) return;
        long start=System.nanoTime();
        while (System.nanoTime()-start<4000000000L) {
            if (!R23Quiet.asleep(R23Quiet.power())) return;
            String report=R23Quiet.run("/system/bin/dumpsys","-t","1","wifip2p");
            long[] ev=null;
            try (BufferedReader in=new BufferedReader(new FileReader("/sys/kernel/debug/wakeup_sources"))) {
                ev=counters(in);
            } catch (IOException | SecurityException ignored) {}
            if (ready(report,(System.nanoTime()-start)/1000000L,ev)) {
                R23Quiet.log(ev==null?"R49 group idle, radio counters unavailable":"R49 group and radios settled");
                return;
            }
            Thread.sleep(150);
        }
        R23Quiet.log("R49 projection drain timed out");
    }

    void close() {
        if (token==null) return;
        try { release.invoke(service,token,0); }
        catch (Exception e) { R23Quiet.log("R48 release on worker exit"); }
        token=null;
    }
}
