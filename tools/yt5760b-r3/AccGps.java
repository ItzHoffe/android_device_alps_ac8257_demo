import java.io.*;
import java.util.concurrent.TimeUnit;
import java.lang.reflect.Method;

// Android 10 IGnss/default. Keep the framework callback and session parameters intact.
public final class AccGps {
    static final String IFACE = "android.hardware.gnss@1.0::IGnss";
    static final int START=2, STOP=3;
    static String run(String... args) throws Exception {
        Process p = new ProcessBuilder(args).start();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(p.getInputStream()))) {
            StringBuilder b = new StringBuilder();
            String s;
            while ((s=r.readLine())!=null) {
                if (b.length()>1048576) throw new IOException("unexpected report length");
                b.append(s).append('\n');
            }
            if (!p.waitFor(2,TimeUnit.SECONDS) || p.exitValue()!=0) throw new IOException(args[0]);
            return b.toString().trim();
        } finally { p.destroy(); }
    }
    static boolean wanted(String dump, boolean pause) {
        boolean active=false, client=false;
        for (String line: dump.split("\n")) {
            String s=line.trim();
            if (s.equals("mStarted=true") || s.startsWith("mStarted=true ")) active=true;
            if (s.startsWith("UpdateRecord[gps ")) {
                if (pause && !s.startsWith("UpdateRecord[gps org.librehu.launcher(")
                          && !s.startsWith("UpdateRecord[gps org.librehu.headunit(")
                          && !s.startsWith("UpdateRecord[gps org.librehu.service(")) return false;
                client=true;
            }
        }
        return active && client;
    }
    // Do not enumerate /proc (hidepid=2). A live location Binder identifies
    // the same system_server instance throughout this one OFF/ON cycle.
    static Object owner() throws Exception {
        return Class.forName("android.os.ServiceManager").getMethod("getService",String.class)
                .invoke(null,"location");
    }
    static boolean sameOwner(Object location) throws Exception {
        return location!=null && location==owner() && (Boolean)Class.forName("android.os.IBinder")
                .getMethod("isBinderAlive").invoke(location);
    }
    static boolean requested(boolean pause,Object location) throws Exception {
        if (!sameOwner(location)) return false;
        String report=run("/system/bin/dumpsys","-t","2","location");
        if (!wanted(report,pause)) return false;
        String mode=run("/system/bin/settings","--user","0","get","secure","location_mode");
        return ("3".equals(mode)||"1".equals(mode)) && sameOwner(location);
    }
    static final class Gnss {
        final Class<?> parcel=Class.forName("android.os.HwParcel");
        final Method tx=Class.forName("android.os.IHwBinder").getMethod("transact",int.class,parcel,parcel,int.class);
        final Object remote=Class.forName("android.os.HwBinder").getMethod("getService",String.class,String.class,boolean.class).invoke(null,IFACE,"default",false);
        Gnss() throws Exception {
            if (remote==null) throw new IOException("GNSS unavailable");
        }
        boolean call(int code) throws Exception {
            Object q=parcel.getConstructor().newInstance(), a=parcel.getConstructor().newInstance();
            try {
                parcel.getMethod("writeInterfaceToken",String.class).invoke(q,IFACE);
                tx.invoke(remote,code,q,a,0);
                parcel.getMethod("verifySuccess").invoke(a);
                return (Boolean) parcel.getMethod("readBool").invoke(a);
            } finally {
                parcel.getMethod("release").invoke(q);
                parcel.getMethod("release").invoke(a);
            }
        }
    }
    // Android 10 STATE_ON, STATE_DISCONNECTED, SCAN_MODE_NONE and CONNECTABLE.
    // Leave pairing, calls, audio, discovery and the adapter enable setting alone.
    static boolean idle(int state, int connection, int mode, boolean discovery, int[] profiles) {
        if (state!=12 || connection!=0 || mode!=21 || discovery || profiles.length!=4) return false;
        for (int p:profiles) if (p!=0) return false;
        return true;
    }
    static boolean asleep() throws Exception {
        String p=run("/system/bin/dumpsys","-t","2","power");
        return java.util.regex.Pattern.compile("(?m)^ *mWakefulness=Asleep *$").matcher(p).find()
            && !p.contains("mWakefulnessChanging=true");
    }
    static final class Radio {
        final Class<?> a=Class.forName("android.bluetooth.BluetoothAdapter");
        final Object adapter;
        Radio() throws Exception {
            Class<?> looper=Class.forName("android.os.Looper");
            if (looper.getMethod("myLooper").invoke(null)==null) looper.getMethod("prepare").invoke(null);
            adapter=a.getMethod("getDefaultAdapter").invoke(null);
        }
        int get(String name) throws Exception {return (Integer)a.getMethod(name).invoke(adapter);}
        boolean change(int mode) throws Exception {
            return (Boolean)a.getMethod("setScanMode",int.class).invoke(adapter,mode);
        }
        boolean quiet() throws Exception {
            if (adapter==null || get("getState")!=12 || get("getScanMode")!=21) return false;
            int[] profiles={1,2,11,16};
            Method profile=a.getMethod("getProfileConnectionState",int.class);
            for (int i=0;i<profiles.length;i++) profiles[i]=(Integer)profile.invoke(adapter,profiles[i]);
            return asleep() && idle(get("getState"),get("getConnectionState"),get("getScanMode"),
                (Boolean)a.getMethod("isDiscovering").invoke(adapter),profiles) && change(20);
        }
        void restore() throws Exception {
            // Wait briefly for a pending asynchronous scan mode callback on fast ACC ON.
            for (int i=0;i<5;i++) {
                if (get("getState")!=12) return;
                int mode=get("getScanMode");
                if (mode==23) return;
                if (mode==20 && change(21)) return;
                Thread.sleep(100);
            }
        }
    }
    static void log(String s) {
        try {
            Class.forName("android.util.Log").getMethod("i",String.class,String.class)
                .invoke(null,"YT-AccGps",s);
        } catch(Exception ignored) {}
    }
    static void resume(Gnss g,Object location) {
        for (int i=0;i<3;i++) {
            try {
                if (i!=0) Thread.sleep(800);
                if (!requested(false,location)) {log("session no longer requested");return;}
                if (g.call(START)) {log("resumed on wake");return;}
            } catch(Exception e) {log("resume check "+e.getClass().getName());}
        }
        log("GNSS resume unsuccessful");
    }
    public static void main(String[] args) throws Exception {
        if (args.length!=1) return;
        if ("inspect".equals(args[0])) {
            new Gnss();
            System.out.println("GNSS available, eligible="+requested(true,owner()));
            return;
        }
        if (!"acc".equals(args[0])) return;
        // The parent cancels before the permit, or closes the socket on ON,
        // resume and UART loss. Never change hardware before its acknowledgement.
        for (int i=0;!asleep();i++) {
            if (i>=5) return;
            Thread.sleep(300);
        }
        System.out.print("R"); System.out.flush();
        if (System.in.read()!=65) return;
        Object location=null;
        Gnss g=null;
        Radio radio=null;
        boolean paused=false, quiet=false;
        try {
            try {
                location=owner();
                if (requested(true,location)) {
                    g=new Gnss();
                    if (asleep() && sameOwner(location)) paused=g.call(STOP);
                }
                log("GNSS paused="+paused);
            } catch(Exception e) {log("GNSS pause check "+e.getClass().getName());}
            try {
                radio=new Radio();
                quiet=radio.quiet();
                log("idle page scan paused="+quiet);
            } catch(Exception e) {log("BT quiet check "+e.getClass().getName());}
            if (paused || quiet) System.in.read();
        } finally {
            try {
                if (quiet) radio.restore();
            } catch(Exception e) {log("BT restore check "+e.getClass().getName());}
            finally {if (paused) resume(g,location);}
        }
    }
}
