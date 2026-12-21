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
    String counters="WLAN Timer  \t158\t\t158\t\t1\t0\t0\nWLAN timeout\t90\t\t75970\t\t68\t0\t0\nbt_drv      \t228\t\t9221\t\t16\t0\t0\n";
    long[] ev=R48Drain.counters(new java.io.BufferedReader(new java.io.StringReader(counters)));
    assert java.util.Arrays.equals(ev,new long[]{158,75970,9221,0});
    for (String bad:new String[]{"",counters.replace("9221","x"),counters.replace("WLAN timeout","WLAN"),counters+counters,counters.replace("16\t0\t0","16")})
        assert R48Drain.counters(new java.io.BufferedReader(new java.io.StringReader(bad)))==null;
    for (int i=0;i<3;i++) {
        String[] lines=counters.split("\n");
        lines[i]=lines[i].replace("\t0\t0","\t0\t512");
        long[] busy=R48Drain.counters(new java.io.BufferedReader(new java.io.StringReader(String.join("\n",lines))));
        assert busy[3]==(1<<i);
        drain=new R48Drain();
        assert !drain.ready(idle,0,ev);
        assert !drain.ready(idle,800,busy);
        assert !drain.ready(idle,900,ev);
        assert !drain.ready(idle,1199,ev);
        assert !drain.ready(idle,1899,ev);
        assert drain.ready(idle,1900,ev);
        long[] burst=ev.clone(); burst[i]++;
        assert !drain.ready(idle,1910,burst);
        assert !drain.ready(s,2010,burst);
        assert !drain.ready(idle,2100,burst);
        assert drain.ready(idle,3100,burst);
    }
    drain=new R48Drain();
    assert !drain.ready(idle,0,null);
    assert drain.ready(idle,750,null);
    drain=new R48Drain();
    assert !drain.bridgeReady(s,0,ev);
    assert !drain.bridgeReady(idle,100,ev);
    assert !drain.bridgeReady(idle,2299,ev);
    assert !drain.bridgeReady(idle,2300,new long[]{158,75970,9221,5});
    assert !drain.bridgeReady(idle,2400,ev);
    assert !drain.bridgeReady(idle,2699,ev);
    assert !drain.bridgeReady(idle,2700,ev);
    long[] rx={158,75970,9222,0};
    assert !drain.bridgeReady(idle,2900,rx);
    assert !drain.bridgeReady(idle,3899,rx);
    assert drain.bridgeReady(idle,3900,rx);
    assert !drain.bridgeReady(s,4000,ev);
    assert !drain.bridgeReady(idle,4100,null);
    assert drain.bridgeReady(idle,6300,null);
    System.out.println("R52 PASS pre-sleep guard, radio overlap, short alarm interval, group return and fallback");
    // R54 cycle 2 sampled bt_drv active for 124 ms at the last capture.
    drain=new R48Drain();
    long[] late={93,50226,3128,4};
    long[] clear={93,50226,3128,0};
    assert !drain.tailReady(12500,late);
    assert !drain.tailReady(12620,clear);
    assert !drain.tailReady(12819,clear);
    assert drain.tailReady(12820,clear);
    for(int k=0;k<3;k++){
        drain=new R48Drain();
        assert !drain.tailReady(12500,clear);
        long[] next=clear.clone();next[k]++;
        assert !drain.tailReady(12700,next);
        next=next.clone();next[3]=1L<<k;
        assert !drain.tailReady(12900,next);
        assert !drain.tailReady(13100,clear);
        assert !drain.tailReady(13299,clear);
        assert drain.tailReady(13300,late);
    }
    assert new R48Drain().tailReady(12500,null);
    System.out.println("R55 PASS late BT hold, 200 ms quiet, new radio events, missing counters and hard cap");
    String pair=" mWakefulness=Asleep\n  PARTIAL_WAKE_LOCK  'bluetooth_timer' ACQ=-1m7s260ms LONG (uid=1002 pid=1007)\n  PARTIAL_WAKE_LOCK  'AudioMix' ACQ=-1m5s14ms LONG (uid=1041 ws=WorkSource{1002})\n";
    assert R23Quiet.sinkBusy(pair);
    for(String bad:new String[]{pair.replace("Asleep","Awake"),pair.replace("1002","10093"),pair.replace("{1002}","{1002, 10093}"),pair.replace("bluetooth_timer","other"),pair+"'AudioIn'",pair+pair,pair+R23Quiet.LOCK,pair+"mWakefulnessChanging=true"})
        assert !R23Quiet.sinkBusy(bad);
    System.out.println("R50 PASS active timer sources, bursts, fallback, Bluetooth audio attribution");
    System.out.println("R48 PASS drain gating, stale group, interrupted teardown and stable samples");
    System.out.println("R46 PASS service, user, P2P owner, screen state and explicit intents");
 }
}
