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
    static String owner() throws Exception {
        return run("/system/bin/pidof","system_server");
    }
    static boolean requested(boolean pause,String pid) throws Exception {
        if (!wanted(run("/system/bin/dumpsys","-t","2","location"),pause)) return false;
        String mode=run("/system/bin/settings","--user","0","get","secure","location_mode");
        return ("3".equals(mode)||"1".equals(mode)) && pid.equals(owner());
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
    static void log(String s) throws Exception {
        Class.forName("android.util.Log").getMethod("i",String.class,String.class).invoke(null,"YT-AccGps",s);
    }
    public static void main(String[] args) throws Exception {
        String pid=owner();
        if (!pid.matches("[0-9]+")) return;
        Gnss g=new Gnss();
        boolean eligible=requested(true,pid);
        if (args.length==1 && "inspect".equals(args[0])) {
            System.out.println("GNSS available, eligible="+eligible);
            return;
        }
        if (args.length!=1 || !"acc".equals(args[0]) || !eligible) return;
        // Parent sends exactly one permit. EOF also balances a lost serial port.
        System.out.print("R"); System.out.flush();
        if (System.in.read()!=65 || !g.call(STOP)) return;
        try {
            log("paused for ACC OFF");
            System.in.read();
        } finally {
            for (int i=0;i<3;i++) {
                if (i!=0) Thread.sleep(800);
                try {
                    if (!requested(false,pid)) {log("session no longer requested");return;}
                    if (g.call(START)) {log("resumed on wake");return;}
                } catch (Exception e) {if (i==2) throw e;}
            }
            log("GNSS resume unsuccessful");
        }
    }
}
