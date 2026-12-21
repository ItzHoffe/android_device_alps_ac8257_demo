import java.lang.reflect.Method;
import java.util.regex.Pattern;

// Android 10. Run only inside the five-second, killable OFF worker.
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

    void awaitIdle() throws Exception {
        if (token==null) return;
        long start=System.nanoTime();
        while ((System.nanoTime()-start)<2400000000L) {
            if (!R23Quiet.asleep(R23Quiet.power())) return;
            String report=R23Quiet.run("/system/bin/dumpsys","-t","1","wifip2p");
            if (settled(report,(System.nanoTime()-start)/1000000L)) {
                R23Quiet.log("R48 projection group settled");
                return;
            }
            Thread.sleep(200);
        }
        R23Quiet.log("R48 projection drain timed out");
    }

    void close() {
        if (token==null) return;
        try { release.invoke(service,token,0); }
        catch (Exception e) { R23Quiet.log("R48 release on worker exit"); }
        token=null;
    }
}
