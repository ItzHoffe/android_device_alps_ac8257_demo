public final class SessionTest {
 public static void main(String[] args) throws Exception {
    String report="  * ServiceRecord{abc124 u0 "+R46Session.SERVICE+"}\n";
    assert R46Session.running(report);
    assert !R46Session.running(report.replace("u0 ","u10 "));
    assert !R46Session.running(report.replace("AapService","AapService2"));
    assert !R46Session.running(report.replace("* ","* Restarting "));
    String s="curState=GroupCreatedState\nmWifiP2pInfo groupFormed: true isGroupOwner: true groupOwnerAddress: /192.168.49.1\n";
    assert R46Session.group(s);
    assert !R46Session.group(s.replace("GroupCreatedState","P2pDisabledState"));
    assert !R46Session.group(s.replace("isGroupOwner: true","isGroupOwner: false"));
    assert !R46Session.group("");
    assert R46Session.awake(" mWakefulness=Awake\n");
    assert !R46Session.awake(" mWakefulness=Asleep\n");
    assert !R46Session.awake(" mWakefulness=Awake\n mWakefulnessChanging=true");
    for(boolean start:new boolean[]{false,true}) {
        String[] argv=R46Session.command(start);
        assert argv[6].equals(R46Session.SERVICE);
        assert argv[8].endsWith(start?"ACTION_START_WIRELESS":"ACTION_STOP_WIRELESS");
        assert argv[10].equals("settings_rearm") && argv[11].equals("true");
    }
    R48Drain drain=new R48Drain();
    String idle="curState=InactiveState\n";
    assert !drain.settled(s,0);
    assert !drain.settled(idle,100);
    assert !drain.settled(idle,849);
    assert !drain.settled(s,850);
    assert !drain.settled(idle,900);
    assert !drain.settled("",1800);
    assert !drain.settled(idle+"groupFormed: true",2000);
    assert !drain.settled("curState=P2pDisabledState",2100);
    assert drain.settled("curState=P2pDisabledState",2850);
    String counters="WLAN Timer  \t158\t\t158\t\t1\nWLAN timeout\t90\t\t75970\t\t68\nbt_drv      \t228\t\t9221\t\t16\n";
    long[] ev=R48Drain.counters(new java.io.BufferedReader(new java.io.StringReader(counters)));
    assert java.util.Arrays.equals(ev,new long[]{158,75970,9221});
    for (String bad:new String[]{"",counters.replace("9221","x"),counters.replace("WLAN timeout","WLAN")})
        assert R48Drain.counters(new java.io.BufferedReader(new java.io.StringReader(bad)))==null;
    drain=new R48Drain();
    assert !drain.ready(idle,0,ev);
    assert !drain.ready(idle,800,ev);
    assert !drain.ready(idle,1000,new long[]{159,75970,9221});
    assert !drain.ready(idle,1200,new long[]{159,75971,9221});
    long[] burst={159,75971,9222};
    assert !drain.ready(idle,1500,burst);
    assert !drain.ready(idle,1749,burst);
    assert drain.ready(idle,1750,burst);
    assert !drain.ready(s,1900,burst);
    assert !drain.ready(idle,2000,burst);
    assert !drain.ready(idle,4299,burst);
    assert drain.ready(idle,4300,burst);
    drain=new R48Drain();
    assert !drain.ready(idle,0,null);
    assert drain.ready(idle,750,null);
    System.out.println("R49 PASS radio bursts, missing counters, P2P restart, no BT events");
    System.out.println("R48 PASS drain gating, stale group, interrupted teardown and stable samples");
    System.out.println("R46 PASS service, user, P2P owner, screen state and explicit intents");
 }
}
