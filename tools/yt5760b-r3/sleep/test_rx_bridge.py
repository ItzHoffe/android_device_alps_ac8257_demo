"""Replay the bridge loop without Android services or real sleeps."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parent
src = (root / "R48Drain.java").read_text()
# Keep all timing, decision and broadcast code. Substitute just the platform.
a = src.index("    static long[] sample()")
b = src.index("    boolean bridgeReady", a)
src = src[:a] + "    static long[] sample() { return Replay.sample(); }\n" + src[b:]
src = src.replace("System.nanoTime()", "Replay.now*1000000L")
src = src.replace("Thread.sleep(", "Replay.advance(")
src = src.replace("R23Quiet.run(", "Replay.run(").replace("R23Quiet.power()", "Replay.power()")
src = src.replace("private Object service, token;", "private Object service, token=new Object();")
harness = r"""
class Replay {
    static long now, lastQuery, first;
    static String mode;
    static int sent;
    static boolean recheck;
    static void advance(long ms) {
        now+=ms;
        if(now>13300) throw new AssertionError("guard extended "+now);
    }
    static String power() {
        if (recheck && mode.equals("wake")) return "mWakefulness=Awake\n";
        return "mWakefulness=Asleep\n"+(mode.equals("call")?"InCall":"");
    }
    static long[] sample() {
        if(mode.equals("missing") && now>8600) return null;
        return new long[]{0,0,100+now*8/1000,4};
    }
    static String run(String... args) throws Exception {
        if (args[0].equals("/system/bin/dumpsys")) {
            recheck=now==lastQuery;
            lastQuery=now;
            if(recheck && mode.equals("slow")) advance(600);
            if(now<first || (recheck && mode.equals("reformed")))
                return "curState=GroupCreatedState\ngroupFormed: true";
            return "curState=InactiveState";
        }
        assert args[0].equals("/system/bin/cmd");
        assert args[args.length-1].equals("org.librehu.yt5760b.A2DP_IDLE");
        assert args[args.length-3].equals("com.android.bluetooth");
        assert now>=first+1800 && now<=10300;
        sent++;
        if(mode.equals("error")) throw new java.io.IOException();
        return "Broadcast completed";
    }
    static void check(String scenario,long idleAt,int expected) throws Exception {
        mode=scenario;first=idleAt;now=0;lastQuery=-1;recheck=false;sent=0;
        new R48Drain().awaitIdle(true);
        assert sent==expected : mode+" sent "+sent;
    }
    public static void main(String[] args) throws Exception {
        check("early",0,1);
        check("late",7842,1);
        check("error",0,1);
        check("too late",8600,0);
        for(String mode:new String[]{"wake","call","reformed","slow","missing"})
            check(mode,7842,0);
        System.out.println("PASS delayed teardown, wake, call, reformed group, stalls, missing data and single dispatch");
    }
}
"""
with tempfile.TemporaryDirectory() as temp:
    tmp = Path(temp)
    (tmp / "R48Drain.java").write_text(src + harness)
    subprocess.run(["javac", "--release", "8", "-d", temp,
                    str(tmp / "R48Drain.java"), str(root / "R23Quiet.java"),
                    str(root / "R46Session.java")], cwd=temp, check=True)
    subprocess.run(["java", "-ea", "-cp", temp, "Replay"], check=True)
