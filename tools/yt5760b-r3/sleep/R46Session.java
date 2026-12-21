import java.util.regex.Pattern;

// Explicit commands handled by LibreHU AapService. Stop the wireless transport
// (including its RFCOMM listeners) without changing the saved connection mode.
public final class R46Session {
    static final String SERVICE=R23Quiet.APP+"/com.andrerinas.openheadunit.aap.AapService";
    static boolean running(String report) {
        return Pattern.compile("(?m)^\\s*\\* ServiceRecord\\{[0-9a-f]+ u0 "+Pattern.quote(SERVICE)+"\\}.*$").matcher(report).find();
    }
    static boolean group(String report) {
        return Pattern.compile("(?m)^\\s*curState=GroupCreatedState\\s*$").matcher(report).find()
            && report.contains("mWifiP2pInfo groupFormed: true isGroupOwner: true groupOwnerAddress: /192.168.49.1");
    }
    static boolean awake(String p) {
        return Pattern.compile("(?m)^ *mWakefulness=Awake *$").matcher(p).find()
            && !p.contains("mWakefulnessChanging=true");
    }
    static boolean active() throws Exception {
        return "10093".equals(R23Quiet.findUid(R23Quiet.run(R23Quiet.CMD,"package","list","packages","-U","--user","0",R23Quiet.APP)))
            && running(R23Quiet.run("/system/bin/dumpsys","-t","1","activity","services",R23Quiet.APP));
    }
    static boolean p2p() throws Exception {
        return group(R23Quiet.run("/system/bin/dumpsys","-t","1","wifip2p"));
    }
    static boolean candidate() throws Exception {
        return p2p() && active() && R23Quiet.asleep(R23Quiet.power());
    }
    static String[] command(boolean start) {
        return new String[]{R23Quiet.CMD,"activity","start-service","--user","0","-n",SERVICE,
            "-a","com.andrerinas.openheadunit.ACTION_"+(start?"START":"STOP")+"_WIRELESS",
            "--ez","settings_rearm","true"};
    }
    public static void main(String[] args) throws Exception {
        if(args.length!=1) System.exit(2);
        boolean start="on".equals(args[0]);
        boolean boot="off-boot".equals(args[0]);
        if(!start && !boot && !"off".equals(args[0])) System.exit(2);
        if(start) {
            if(!awake(R23Quiet.power()) || !active() || !awake(R23Quiet.power())) System.exit(3);
        } else if(!candidate()) System.exit(4);
        R48Drain drain=new R48Drain();
        if (!start) drain.acquire();
        int status=0;
        try {
            if (!start && !R23Quiet.asleep(R23Quiet.power())) return;
            String result=R23Quiet.run(command(start));
            if(!result.contains("Starting service:") || result.contains("Error:")) status=5;
            else {
                R23Quiet.log(start?"R48 wireless rearm requested":"R48 wireless stop requested");
                if (boot) {
                    // The native parent cancels this group on ON or resume.
                    String power=R23Quiet.power();
                    if (R23Quiet.asleep(power) && R23Quiet.held(power,"10093"))
                        R23Quiet.receiver(power);
                    if (R23Quiet.delivered) status=23;
                }
                if (!start) drain.awaitIdle();
            }
        } finally {
            drain.close();
        }
        if (status!=0) System.exit(status);
    }
}
