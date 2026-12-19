from pathlib import Path
import tempfile,subprocess
here=Path(__file__).resolve().parent
src=here
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 s=(src/'R23Quiet.java').read_text()
 # Replace Android command transport only. Keep decision logic and reflection.
 s=s[:s.index('        Process p=')]+'''        return Scenario.cmd(argv);
    }
'''+s[s.index('    static void log'):]
 (d/'R23Quiet.java').write_text(s)
 (d/'Looper.java').write_text('package android.os; public class Looper {public static Object myLooper(){return new Object();}}')
 (d/'BluetoothAdapter.java').write_text('''package android.bluetooth;
 public class BluetoothAdapter {
 public static int state,conn,cancels;public static boolean scan;
 public static BluetoothAdapter getDefaultAdapter(){return new BluetoothAdapter();}
 public static int busy,status; public int getProfileConnectionState(int id){return id==busy?status:0;}
 public int getState(){return state;}
 public int getConnectionState(){return conn;}
 public boolean isDiscovering(){return scan;}
 public boolean cancelDiscovery(){cancels++;return true;}
 }''')
 (d/'Scenario.java').write_text("""
import android.bluetooth.BluetoothAdapter;
class Scenario extends BluetoothAdapter {
 static int broadcasts,variation;
 static String sleep="  mWakefulness=Asleep\\n  mWakefulnessChanging=false\\n  PARTIAL_WAKE_LOCK  'HeadunitRevived::BootAutoStart' ACQ=-1s (uid=10093 pid=3280)\\n";
 static String cmd(String... a) {
   if(a[1].equals("package"))return "package:org.librehu.headunit uid:10093";
   if(a[1].equals("activity")){
    assert String.join(" ",a).equals("/system/bin/cmd activity broadcast --user 0 --receiver-registered-only --receiver-foreground -p org.librehu.headunit -a android.intent.action.SCREEN_OFF");
    broadcasts++;return "Broadcast completed";
   }
   assert a[1].equals("power");
   if(variation==1)return sleep.replace("Asleep","Awake");
   if(variation==2)conn=2;
   if(variation==3)scan=false;
   if(variation==4)state=10;
   if(variation==5)return sleep.replace("10093","10094");
   if(variation==6)return sleep.replace("false","true");
   return sleep;
 }
 public static void main(String[] args)throws Exception{
  for(int j=0;j<=6;j++){
   variation=j;state=12;conn=cancels=broadcasts=0;scan=true;
   R23Quiet.receiver(sleep);
   assert broadcasts==((j==1||j==5||j==6)?0:1);
   state=12;conn=0;scan=true;
   R23Quiet.bluetooth();
   assert cancels==((j==0||j==5)?1:0);
  }
  variation=0;conn=0;state=12;scan=true;cancels=0;
  for(int id:new int[]{1,2,11,16})for(int st=1;st<=3;st++){
   busy=id;status=st;R23Quiet.bluetooth();assert cancels==0;
  }
  busy=0; broadcasts=0;R23Quiet.delivered=false;
  R23Quiet.main(new String[]{"bt-only"});assert broadcasts==0 && cancels==1;
  System.out.println("PASS 12 profile transitions and Bluetooth-only retry");
  System.out.println("PASS 14 mock decisions including wake, UID change, connection, inquiry ended, adapter off and sleep transition");
 }
}
""")
 subprocess.run(['javac','-d',tmp,*map(str,d.glob('*.java')),str(src/'Test.java')],check=True)
 for name in ['Test','Scenario']:
  subprocess.run(['java','-ea','-cp',tmp,name],check=True)
