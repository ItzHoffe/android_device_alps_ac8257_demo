import android.location.ILocationManager;
import android.os.Binder;
import android.os.Bundle;
import android.os.IBinder;
import android.os.IPowerManager;
import android.os.ServiceManager;
import android.system.Os;
import android.system.OsConstants;
import android.system.StructPollfd;
import java.io.*;
import java.lang.reflect.Method;

// Android 10. Only the ACC daemon's socket handshake authorizes an OFF lease.
public final class AccGps {
    static boolean asleep() throws Exception {
        IPowerManager pm=IPowerManager.Stub.asInterface(ServiceManager.checkService("power"));
        return pm!=null && !pm.isInteractive();
    }

    static boolean command(ILocationManager location, IBinder token, boolean off) throws Exception {
        Bundle b=new Bundle();
        b.putBinder("lease",token);
        b.putBoolean("off",off);
        return location.sendExtraCommand("gps","yt5760b.acc.lease",b);
    }

    static boolean closed(int ms) throws Exception {
        StructPollfd p=new StructPollfd();
        p.fd=FileDescriptor.in;
        p.events=(short)OsConstants.POLLIN;
        return Os.poll(new StructPollfd[]{p},ms)>0;
    }

    // Android 10 STATE_ON, STATE_DISCONNECTED, SCAN_MODE_NONE and CONNECTABLE.
    // Leave pairing, calls, audio, discovery and the adapter enable setting alone.
    static boolean idle(int state, int connection, int mode, boolean discovery, int[] profiles) {
        if (state!=12 || connection!=0 || mode!=21 || discovery || profiles.length!=4) return false;
        for (int p:profiles) if (p!=0) return false;
        return true;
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

    public static void main(String[] args) throws Exception {
        if (args.length!=1 || !"acc".equals(args[0])) return;
        // The parent cancels pre-permit on rapid ON and closes the socket on resume.
        FileInputStream lease=new FileInputStream(FileDescriptor.in);
        FileOutputStream permit=new FileOutputStream(FileDescriptor.out);
        permit.write('R');
        permit.flush();
        if (lease.read()!='A') return;
        IBinder token=new Binder();
        ILocationManager location=null;
        Radio radio=null;
        boolean sent=false, quiet=false;
        try {
            // Permit first so slow framework startup cannot race the six-second parent timeout.
            for (int i=0;i<48 && !asleep();i++) if (closed(250)) return;
            for (int i=0;i<7 && !closed(0) && asleep();i++) {
                if (!sent) try {
                    location=ILocationManager.Stub.asInterface(ServiceManager.checkService("location"));
                    if (location!=null && !closed(0)) sent=command(location,token,true);
                } catch (Exception e) {log("location lease "+e.getClass().getName());}
                if (!quiet && !closed(0)) try {
                    if (radio==null) radio=new Radio();
                    quiet=radio.quiet();
                } catch (Exception e) {log("BT quiet "+e.getClass().getName());}
                log("R40 lease="+sent+" quiet="+quiet);
                if (sent && quiet) break;
                if (i<6 && closed(Math.min(5000,1500*(i+1)))) return;
            }
            if (sent || quiet) lease.read();
        } finally {
            // A dead worker also releases its token in system_server.
            try {
                if (sent) command(location,token,false);
            } finally {
                if (quiet) radio.restore();
            }
        }
    }
}
