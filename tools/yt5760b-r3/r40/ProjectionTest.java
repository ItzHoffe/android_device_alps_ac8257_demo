final class ProjectionTest {
    public static void main(String[] args) {
        String w="  mCurrentFocus=Window{bd274d5 u0 "+R40Projection.MAIN+"}";
        assert R40Projection.foreground(w);
        assert !R40Projection.foreground(w.replace("MainActivity","AapProjectionActivity"));
        assert !R40Projection.foreground(w.replace("u0","u10"));
        String b="enabled: true\nConnectionState: STATE_DISCONNECTED";
        assert R40Projection.idle(b,"Wi-Fi is enabled\n");
        assert !R40Projection.idle(b,"Wi-Fi is disabled");
        assert !R40Projection.idle(b.replace("DISCONNECTED","CONNECTED"),"Wi-Fi is enabled");
        assert !R40Projection.idle("","Wi-Fi is enabled");
        String d="curState=P2pDisabledState\nmWifiP2pInfo groupFormed: false isGroupOwner: false groupOwnerAddress: null";
        assert R40Projection.failed(d);
        assert !R40Projection.failed(d.replace("P2pDisabledState","GroupCreatedState"));
        assert !R40Projection.failed(d.replace("false","true"));
        assert !R40Projection.failed("");
        System.out.println("Projection state checks passed");
    }
}
