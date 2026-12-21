import java.io.*;
import java.lang.reflect.Method;
import java.util.concurrent.TimeUnit;
import java.util.regex.*;

// Short-lived child of the YT5760B ACC process. The parent cancels the group
// on MCU ON, kernel resume or UART loss. This worker never takes a wake lock.
public final class R23Quiet {
    static final String APP="org.librehu.headunit";
    static final String LOCK="HeadunitRevived::BootAutoStart";
    static final String CMD="/system/bin/cmd";
    static String run(String... argv) throws Exception {
        Process p=new ProcessBuilder(argv).redirectErrorStream(true).start();
        try (BufferedReader r=new BufferedReader(new InputStreamReader(p.getInputStream()))) {
            StringBuilder result=new StringBuilder();
            String line;
            while((line=r.readLine())!=null) {
                if(result.length()+line.length()>1048576) throw new IOException("report size");
                result.append(line).append('\n');
            }
            if(!p.waitFor(1,TimeUnit.SECONDS) || p.exitValue()!=0) throw new IOException(argv[0]);
            return result.toString();
        } finally { p.destroy(); }
    }
    static void log(String s) {
        try {
            Class.forName("android.util.Log").getMethod("i",String.class,String.class)
                .invoke(null,"YT-R23",s);
        } catch(Exception ignored) {}
        System.err.println("R23 "+s);
    }
    static boolean asleep(String power) {
        return Pattern.compile("(?m)^ *mWakefulness=Asleep *$").matcher(power).find()
            && !power.contains("mWakefulnessChanging=true");
    }
    static boolean held(String power, String uid) {
        return uid.matches("[0-9]+") && Pattern.compile("(?m)^ *PARTIAL_WAKE_LOCK +'"
            +Pattern.quote(LOCK)+"'[^\\n]*\\(uid="+uid+"[ )]").matcher(power).find();
    }
    static String power() throws Exception { return run("/system/bin/dumpsys","power"); }
    static String findUid(String list) {
        Matcher m=Pattern.compile("(?m)^package:org\\.librehu\\.headunit +uid:([0-9]+) *$").matcher(list);
        return m.find()?m.group(1):"";
    }
    static boolean receiverAudio(String power, String uid) {
        // Match AudioFlinger's single-client WorkSource only. Never act on
        // unrelated audio, a shared WorkSource or a partial UID match.
        return uid.equals("10093") && Pattern.compile("(?m)^ *PARTIAL_WAKE_LOCK +'AudioMix'[^\\n]*"
            +"\\(uid=1041 ws=WorkSource\\{"+uid+"\\}\\) *$").matcher(power).find();
    }
    static boolean delivered;
    static void receiver(String snapshot) throws Exception {
        if(!snapshot.contains(LOCK) && !snapshot.contains("AudioMix")) {log("boot lock absent");return;}
        String uid=findUid(run(CMD,"package","list","packages","-U","--user","0",APP));
        if(!"10093".equals(uid) || (!held(snapshot,uid) && !receiverAudio(snapshot,uid))) {log("lock owner mismatch");return;}
        String now=power();
        if(!asleep(now))return;
        if(receiverAudio(snapshot,uid) && receiverAudio(now,uid)) {
            // Let the receiver tear down its own projection and Wi-Fi session.
            // No adapter toggles, global broadcasts or force-stop.
            String r=run(CMD,"activity","broadcast","--user","0","--receiver-registered-only",
                "--receiver-foreground","-p",APP,"-a","xy.android.acc.off");
            log("late audio OFF completed="+r.contains("Broadcast completed"));
            now=power();
        }
        if(delivered || !asleep(now) || !held(now,uid))return;
        // The registered receiver releases W in SCREEN_OFF, not in xy.android.acc.off.
        // Never start a stopped app, send globally or send a synthetic power key.
        String result=run(CMD,"activity","broadcast","--user","0","--receiver-registered-only",
            "--receiver-foreground","-p",APP,"-a","android.intent.action.SCREEN_OFF");
        delivered=result.contains("Broadcast completed");
        log("late SCREEN_OFF completed="+result.contains("Broadcast completed")
            +" lockStillHeld="+held(power(),uid));
    }
    static boolean canCancel(boolean sleeping, int state, int connection, boolean discovering) {
        return sleeping && state==12 && connection==0 && discovering;
    }
    static String counter() {
        try(BufferedReader r=new BufferedReader(new FileReader("/sys/kernel/debug/wakeup_sources"))) {
            String s;
            while((s=r.readLine())!=null) {
                String[] cols=s.trim().split("\\s+");
                if(cols.length>=5 && cols[0].equals("bt_drv"))return cols[2]+"/"+cols[3];
            }
        } catch(IOException ignored) {}
        return "unknown";
    }
    static void bluetooth() throws Exception {
        Class<?> looper=Class.forName("android.os.Looper");
        if(looper.getMethod("myLooper").invoke(null)==null)looper.getMethod("prepare").invoke(null);
        Class<?> a=Class.forName("android.bluetooth.BluetoothAdapter");
        Object bt=a.getMethod("getDefaultAdapter").invoke(null);
        if(bt==null)return;
        int state=(Integer)a.getMethod("getState").invoke(bt);
        if(state!=12){log("BT state="+state);return;}
        int conn=(Integer)a.getMethod("getConnectionState").invoke(bt);
        boolean scan=(Boolean)a.getMethod("isDiscovering").invoke(bt);
        log("bt_drv events/wakes="+counter()+" discovery="+scan+" connection="+conn);
        if(!scan || conn!=0 || !asleep(power()))return;
        // The adapter and profile state transitions can arrive out of order.
        Method profile=a.getMethod("getProfileConnectionState",int.class);
        // HFP, A2DP, A2DP sink, headset client. Never initiate a connection.
        for(int id:new int[]{1,2,11,16}) {
            if((Integer)profile.invoke(bt,id)!=0){log("skip inquiry cancel, profile busy="+id);return;}
        }
        if(canCancel(asleep(power()),(Integer)a.getMethod("getState").invoke(bt),
                     (Integer)a.getMethod("getConnectionState").invoke(bt),
                     (Boolean)a.getMethod("isDiscovering").invoke(bt))) {
            log("classic inquiry cancelled="+a.getMethod("cancelDiscovery").invoke(bt));
        }
    }
    // A boot with ACC still off can reconnect the Bluetooth sink even
    // without projection. Only consider Android's non-toggle pause once.
    static boolean sinkBusy(String p) {
        if (!asleep(p) || p.contains(LOCK) || p.contains("'AudioIn'") ||
            p.contains("InCall") || p.contains("ProximitySensor=true")) return false;
        int pos=p.indexOf("'AudioMix'");
        if(pos<0 || pos!=p.lastIndexOf("'AudioMix'")) return false;
        return Pattern.compile("(?m)^ *PARTIAL_WAKE_LOCK +'AudioMix' ACQ=-[^\\n]*\\(uid=1041 ws=WorkSource\\{1002\\}\\) *$").matcher(p).find()
            && Pattern.compile("(?m)^ *PARTIAL_WAKE_LOCK +'bluetooth_timer' ACQ=-[^\\n]*\\(uid=1002 pid=[0-9]+\\) *$").matcher(p).find();
    }
    static void pauseSink(String p) throws Exception {
        if (!sinkBusy(p)) return;
        String group=run("/system/bin/dumpsys","-t","1","wifip2p");
        if (!R48Drain.inactive(group)) return;
        Thread.sleep(350);
        if (!sinkBusy(power())) return;
        // Android routes MEDIA_PAUSE to its current media session.
        run("/system/bin/input","keyevent","KEYCODE_MEDIA_PAUSE");
        log("R50 Bluetooth audio pause requested");
    }
    public static void main(String[] args) throws Exception {
        if((args.length!=1 && args.length!=2) || !("first".equals(args[0])||"retry".equals(args[0])||"bt-only".equals(args[0])))return;
        String s=power();
        if(!asleep(s)) {log("skip, not asleep");return;}
        try {delivered="bt-only".equals(args[0]); receiver(s);} catch(Exception e){log("receiver error "+e.getClass().getName());}
        if(args.length==2 && "audio-check".equals(args[1]) && !"first".equals(args[0])) {
            try {pauseSink(s);} catch(Exception e){log("R50 pause unavailable "+e.getClass().getName());}
        }
        try {bluetooth();} catch(Exception e){log("BT error "+e.getClass().getName());}
        // Detect a live wireless group independently of audio and the startup lock.
        try { if(R46Session.candidate()) System.exit(delivered?25:24); }
        catch(Exception e){log("R46 group check failed "+e.getClass().getName());}
        if(delivered)System.exit(23); // tell ACC parent to keep later checks Bluetooth-only
    }
}
