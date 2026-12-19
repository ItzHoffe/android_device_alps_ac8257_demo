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
        System.out.println("GPS client guards passed");
    }
}
