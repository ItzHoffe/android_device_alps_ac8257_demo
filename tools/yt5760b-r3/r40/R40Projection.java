import java.io.*;
import java.util.concurrent.TimeUnit;

// No wake lock. Only recover a lost group during startup with the receiver in front.
public final class R40Projection {
    static final String PKG="org.librehu.headunit";
    static final String MAIN=PKG+"/com.andrerinas.openheadunit.main.MainActivity";
    static String run(String... args) throws Exception {
        Process p=new ProcessBuilder(args).redirectErrorStream(true).start();
        ByteArrayOutputStream buf=new ByteArrayOutputStream();
        try (InputStream in=p.getInputStream()) {
            p.getOutputStream().close();
            byte[] b=new byte[8192];
            long end=System.nanoTime()+4000000000L;
            for (;;) {
                if (System.nanoTime()>end || buf.size()>4194304) return "";
                if (in.available()==0 && !p.waitFor(20,TimeUnit.MILLISECONDS)) continue;
                int n=in.read(b);
                if (n<0) break;
                buf.write(b,0,n);
            }
            return p.waitFor(200,TimeUnit.MILLISECONDS) && p.exitValue()==0
                ? buf.toString("UTF-8") : "";
        } finally { if (p.isAlive()) p.destroyForcibly(); }
    }
    static String dump(String service) throws Exception {
        return run("/system/bin/dumpsys","-t","2",service);
    }
    static boolean foreground(String w) {
        for (String line:w.split("\n"))
            if (line.contains("mCurrentFocus=Window{")) return line.trim().endsWith(" u0 "+MAIN+"}");
        return false;
    }
    static boolean failed(String s) {
        return s.contains("curState=P2pDisabledState") &&
            s.contains("mWifiP2pInfo groupFormed: false isGroupOwner: false groupOwnerAddress: null");
    }
    static boolean idle(String bt,String wifi) {
        return bt.contains("enabled: true") && bt.contains("ConnectionState: STATE_DISCONNECTED")
            && !bt.contains("ConnectionState: STATE_CONNECTED") && wifi.startsWith("Wi-Fi is enabled");
    }
    static boolean awake() throws Exception {return dump("power").contains("mWakefulness=Awake");}
    static boolean mainVisible() throws Exception {
        return foreground(run("/system/bin/dumpsys","-t","2","window","windows"));
    }
    static boolean eligible() throws Exception {
        return awake() && mainVisible() && failed(dump("wifip2p"))
            && idle(dump("bluetooth_manager"),dump("wifi"));
    }
    public static void main(String[] args) throws Exception {
        long end=System.nanoTime()+360000000000L;
        boolean seen=false;
        while (System.nanoTime()<end) {
            Thread.sleep(6000);
            if (!awake()) return;
            if (!mainVisible()) { if(seen) return; continue; }
            String s=dump("wifip2p");
            if (s.contains("curState=GroupCreatedState") &&
                s.contains("mWifiP2pInfo groupFormed: true isGroupOwner: true")) seen=true;
            if (!seen || !failed(s) || !eligible()) continue;
            Thread.sleep(9000);
            if (eligible() && run("/system/bin/cmd","package","list","packages","-U","--user","0",PKG)
                    .trim().equals("package:"+PKG+" uid:10093") && failed(dump("wifip2p"))
                    && awake() && mainVisible())
                run("/system/bin/cmd","activity","start-activity","-S","--user","0","-n",MAIN);
            return;
        }
    }
}
