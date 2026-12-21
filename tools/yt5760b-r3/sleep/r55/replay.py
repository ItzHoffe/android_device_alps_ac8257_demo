from pathlib import Path
src=Path('device/tools/yt5760b-r3/sleep/R48Drain.java').read_text()
src=src.replace('void main(', 'void originalMain(')
a=src.index('    private void finishRx')
b=src.index('    void awaitIdle()',a)
body=src[a:b].replace('System.nanoTime()', '(time*1000000L)').replace('Thread.sleep(', 'time+=(').replace('sample()', 'rx()')
src=src[:a]+body+src[b:]
src=src[:-2]+"""
    static long time, endBurst;
    static long[] rx(){
        return new long[]{93,50226,3128+(time<endBurst?(time-12500)/40:(endBurst-12500)/40),time<endBurst?4:0};
    }
    static void runTrace(long end, boolean active, long want) throws Exception {
        time=12500;endBurst=end;
        R48Drain d=new R48Drain();
        d.stable=4500;
        d.last=new long[]{93,50226,3128,active?4:0};
        d.finishRx(0);
        if(time!=want)throw new AssertionError(time+" vs "+want);
    }
    public static void main(String[] args) throws Exception {
        runTrace(12500,false,12500);
        runTrace(12500,true,12700);
        runTrace(12620,true,12820);
        runTrace(14000,true,13300);
        System.out.println("PASS idle fast path, last busy sample, burst then quiet, continuous traffic cap");
    }
}
"""
Path('playback/R48Drain.java').write_text(src)
