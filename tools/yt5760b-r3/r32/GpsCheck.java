public final class GpsCheck {
    static String client(String name) {
        return "  UpdateRecord[gps org.librehu." + name + "(10089 foreground) Request[...]\n";
    }
    public static void main(String[] args) {
        String active="  mStarted=true   (changed +2s ago)\n";
        String mixed=active+client("launcher")+client("headunit");
        assert AccGps.wanted(mixed,true);
        assert AccGps.wanted(active+client("service"),true);
        assert !AccGps.wanted(mixed+client("headunit.other"),true);
        assert !AccGps.wanted(mixed+client("other"),true);
        assert !AccGps.wanted(active,true);
        assert !AccGps.wanted("mStarted=false\n"+client("launcher"),true);
        assert AccGps.wanted(active+client("other"),false);
        int[] idle={0,0,0,0};
        assert AccGps.idle(12,0,21,false,idle);
        assert !AccGps.idle(10,0,21,false,idle);
        assert !AccGps.idle(12,0,23,false,idle);
        assert !AccGps.idle(12,0,20,false,idle);
        assert !AccGps.idle(12,0,21,true,idle);
        assert !AccGps.idle(12,2,21,false,idle);
        for (int i=0;i<4;i++) {
            int[] p=idle.clone(); p[i]=1;
            assert !AccGps.idle(12,0,21,false,p);
        }
        System.out.println("GPS and Bluetooth client guards passed");
    }
}
