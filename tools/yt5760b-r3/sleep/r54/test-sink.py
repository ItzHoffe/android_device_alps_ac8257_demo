from pathlib import Path
import tempfile,subprocess
src=Path('bt/A2dpSinkStreamHandler.java').read_text()
body=src[src.index('    private static final String ACC_IDLE'):src.index('    void requestAudioFocus(')]
assert 'android.permission.DEVICE_POWER' in body
with tempfile.TemporaryDirectory() as temp:
 p=Path(temp)/'Sink.java'
 p.write_text("""import java.util.*;
class Sink {
 static final int DELAYED_PAUSE=1;
 static final String TAG="";
 static class Log {static void i(String t,String s){}}
 static class BluetoothProfile {static final int STATE_DISCONNECTED=0, CONNECTION_POLICY_FORBIDDEN=0;}
 static class AudioManager {static final int AUDIOFOCUS_GAIN=1,MODE_NORMAL=0;}
 static class SystemClock {static long time;static long elapsedRealtime(){return time;}}
 static class BluetoothDevice {static final int BOND_BONDED=12;int bond=12;int getBondState(){return bond;}}
 static class Intent {static final String ACTION_SCREEN_ON="on";String action;Intent(String a){action=a;}String getAction(){return action;}}
 static class IntentFilter {IntentFilter(String a){} void addAction(String a){}}
 abstract static class BroadcastReceiver {public abstract void onReceive(Context c,Intent i);}
 static class PowerManager {boolean on;boolean isInteractive(){return on;}}
 static class Context {
 PowerManager pm=new PowerManager(); PowerManager getSystemService(Class c){return pm;}
 void registerReceiver(BroadcastReceiver r,IntentFilter f,String s,Sink handler){assert s.equals("android.permission.DEVICE_POWER");}
 void unregisterReceiver(BroadcastReceiver r){}
 }
 Context mContext=new Context();
 Sink mAudioManager=this,mA2dpSinkService=this;
 int mAudioFocus=1,mode,pauses,loss,drops,restores,state=2,priority=100;
 boolean mStreamAvailable=true,mSentPause=true,call;
 BluetoothDevice dev=new BluetoothDevice();List<BluetoothDevice> devices=new ArrayList<>(Arrays.asList(dev));
 int getMode(){return mode;} boolean inCallFromStreamingDevice(){return call;}
 List<BluetoothDevice> getConnectedDevices(){return devices;}
 int getConnectionState(BluetoothDevice d){return state;}
 int getConnectionPolicy(BluetoothDevice d){return priority;}
 boolean disconnect(BluetoothDevice d){assert d==dev;drops++;return true;}
 boolean connect(BluetoothDevice d){assert d==dev;restores++;return true;}
 void sendAvrcpPause(){pauses++;}void abandonAudioFocus(){loss++;mAudioFocus=0;}
 Runnable task;
 boolean hasCallbacks(Runnable r){return task==r;} void removeCallbacks(Runnable r){if(task==r)task=null;} void postDelayed(Runnable r,int ms){task=r;}
 void removeMessages(int i){}
 """+body+"""
 void off(long time){SystemClock.time=time;accReceiver.onReceive(mContext,new Intent(ACC_IDLE));}
 void wake(){mContext.pm.on=true;accReceiver.onReceive(mContext,new Intent("on"));}
 void down(){state=0;devices.clear();}
 static Sink start(){Sink s=new Sink();s.registerAcc();s.transportChanged(s.dev,true);return s;}
 static Sink dropped(){Sink s=start();s.off(0);s.off(10000);assert s.drops==1;return s;}
 public static void main(String[] args){
 Sink s=start();s.mode=2;s.off(0);s.mode=0;s.call=true;s.off(1);s.call=false;
 s.dev.bond=10;s.off(2);s.dev.bond=12;s.devices.add(new BluetoothDevice());s.off(3);
 s.devices.clear();s.off(4);s.devices.add(s.dev);s.wake();s.off(5);
 assert s.pauses==0 && s.drops==0;
 s=start();s.off(0);assert s.pauses==1&&s.loss==1&&!s.mStreamAvailable&&!s.mSentPause&&s.drops==0;
 s.off(4999);assert s.pauses==1;s.wake();assert s.restores==0;
 s=dropped();s.off(22000);assert s.drops==1;s.wake();assert s.task!=null&&s.restores==0;
 s.down();s.task.run();s.wake();assert s.restores==1;
 s=dropped();s.down();s.dev.bond=10;s.wake();assert s.restores==0;
 s=dropped();s.down();s.priority=0;s.wake();assert s.restores==0;
 s=dropped();s.down();s.devices.add(new BluetoothDevice());s.wake();assert s.restores==0;
 s=dropped();s.wake();s.mContext.pm.on=false;s.down();s.task.run();assert s.restores==0;
 s.unregisterAcc();s.wake();assert s.restores==0 && s.task==null;
 s=dropped();s.wake();for(int i=0;i<5;i++){Runnable r=s.task;s.task=null;r.run();}assert s.task==null;
 s=start();s.off(0);assert s.task!=null;SystemClock.time=6000;s.task.run();assert s.drops==1;
 s=start();s.off(0);s.transportChanged(s.dev,false);assert s.task==null;s.off(10000);assert s.drops==0;
 s.transportChanged(s.dev,true);assert s.task!=null;SystemClock.time=16000;s.task.run();assert s.drops==1;
 s=start();s.off(0);Runnable stale=s.task;s.wake();SystemClock.time=6000;stale.run();assert s.drops==0;
 s=start();s.off(0);s.call=true;SystemClock.time=6000;s.task.run();assert s.drops==0;
 s=start();s.off(0);s.mode=2;SystemClock.time=6000;s.task.run();assert s.drops==0;
 s=start();s.off(0);s.transportChanged(new BluetoothDevice(),true);SystemClock.time=6000;s.task.run();assert s.drops==0;
 s=start();s.off(0);SystemClock.time=37000;s.task.run();assert s.drops==0;
 s=start();s.off(0);s.unregisterAcc();assert s.task==null;
 System.out.println("PASS R54 transport timer without second broadcast, stop, restart, stale timer, calls, peer change, expiry and shutdown");
 System.out.println("PASS guarded sink pause, call and interactive exclusion, duplicate, delayed profile fallback, rapid wake, bounded restore, peer and bond checks, cancellation");
 }
}""")
 subprocess.run(['javac','-d',temp,str(p)],check=True)
 subprocess.run(['java','-ea','-cp',temp,'Sink'],check=True)
