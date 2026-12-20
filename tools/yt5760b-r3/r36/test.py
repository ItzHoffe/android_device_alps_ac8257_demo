"""Exercise actual extracted handler code with a fake uptime and power state."""
from pathlib import Path
import subprocess
s=Path('merged/frameworks/base/services/core/java/com/android/server/location/GnssLocationProvider.java').read_text()
watch=s[s.index('    private void checkYtReceiver()'):s.index('        mHandler.removeCallbacks(mYtWatch);')+len('        mHandler.removeCallbacks(mYtWatch);')]
assert watch.count('startNavigating();')==1
assert s.index('mHandler.removeCallbacks(mYtWatch);',s.index('private void stopNavigating()'))<s.index('native_stop();',s.index('private void stopNavigating()'))
assert 'if (info.mSvCount > 0) mYtLastSignal' in s
assert 'if (mStarted && hasLatLong) mYtLastSignal' in s
assert 'mFixRequestTime - mYtLastTimeRequest >= 600000L' in s
t=Path('merged/frameworks/base/services/core/java/com/android/server/NewNetworkTimeUpdateService.java').read_text()
clock=t[t.index('        final String migrated'):t.index('        registerForTelephonyIntents();')]
java="""
class Test35 {
    static final long YT_ACQUIRE_MS=180000L;
    boolean mStarted=true, enabled=true, mShutdown, mYtRetried, screen=true, emergency;
    boolean reportLocation=true, locationSettingsIgnored;
    Test35 mHandler=this, mNIHandler=this, mPowerManager=this, mProviderRequest=this;
    Runnable mYtWatch=this::checkYtReceiver;
    int mFixInterval=1000, mYtRecoveries, stops, starts;
    long mYtLastSignal, delay;
    static class SystemClock {static long uptimeMillis(){return 181000;}}
    boolean isGpsEnabled(){return enabled;}
    boolean isInteractive(){return screen;}
    boolean getInEmergency(){return emergency;}
    void stopNavigating(){stops++;}
    void startNavigating(){starts++;mYtRetried=false;}
    void postDelayed(Runnable r,long ms){delay=ms;}
    void removeCallbacks(Runnable r){delay=0;}
""" +watch+"""
    }
    static class Settings {
        static class Global {
            static String AUTO_TIME="auto_time";
            static int getInt(Test35 r,String key,int d){return r.marker;}
            static boolean putInt(Test35 r,String k,int v){
                if(k.equals(AUTO_TIME)){if(r.fail)return false;r.auto=true;}
                else r.marker=v;
                return true;
            }
        }
    }
    int marker; boolean auto,fail;
    boolean isAutomaticTimeRequested(){return auto;}
    void migrate(){
        Test35 resolver=this;
""" +clock+"""
    }
    public static void main(String[] args){
        Test35 t=new Test35();
        t.fail=true;t.migrate();assert t.marker==0;
        t.fail=false;t.migrate();assert t.auto && t.marker==1;
        t.auto=false;t.migrate();assert !t.auto;
        for(int i=0;i<10;i++){
            t=new Test35();
            switch(i){
            case 0:t.mStarted=false;break;
            case 1:t.enabled=false;break;
            case 2:t.screen=false;break;
            case 3:t.emergency=true;break;
            case 4:t.locationSettingsIgnored=true;break;
            case 5:t.mProviderRequest=null;break;
            case 6:t.reportLocation=false;break;
            case 7:t.mFixInterval=600000;break;
            case 8:t.mShutdown=true;break;
            case 9:t.mYtLastSignal=180000;break;
            }
            t.checkYtReceiver();assert t.stops==0 && t.starts==0;
            assert t.delay==(i==9?179000:0);
        }
        t=new Test35();t.checkYtReceiver();t.checkYtReceiver();
        assert t.stops==1 && t.starts==1 && t.mYtRecoveries==1;
        System.out.println("GNSS retry, cancellation guards and one-time clock migration passed");
    }
}
"""
Path('Test35.java').write_text(java)
subprocess.run(['javac','Test35.java'],check=True)
subprocess.run(['java','-ea','Test35'],check=True)
