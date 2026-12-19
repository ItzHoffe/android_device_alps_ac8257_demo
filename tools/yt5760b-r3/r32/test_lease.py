"""Run the ACC helper with simulated Android service objects and no hardware."""
from pathlib import Path
import tempfile, subprocess
root=Path(__file__).resolve().parent
src=root/'AccGps.java'
if not src.exists(): src=root.parent/'AccGps.java'
with tempfile.TemporaryDirectory() as tmp:
    files=[]
    def add(name,s):
        p=Path(tmp)/(name+'.java')
        p.write_text(s)
        files.append(str(p))
    s=src.read_text()
    s=s[:s.index('    static String run(')]+'''
    static String run(String... args) {
        if(args[0].endsWith("settings"))return "3";
        if(args[args.length-1].equals("power"))return "mWakefulness=Asleep";
        return "mStarted=true\\nUpdateRecord[gps org.librehu." + Mock.client + "(100)";
    }
''' +s[s.index('    static boolean wanted'):]
    add('AccGps',s)
    add('IBinder','package android.os; public interface IBinder { boolean isBinderAlive(); }')
    add('ServiceManager','''package android.os;
public class ServiceManager {
 public static boolean alive=true;
 public static IBinder binder=()->alive;
 public static IBinder getService(String name){return binder;}
}''')
    add('Looper','package android.os; public class Looper {public static Object myLooper(){return new Object();}}')
    add('HwParcel','''package android.os;
public class HwParcel {
 public void writeInterfaceToken(String s){} public void verifySuccess(){}
 public boolean readBool(){return true;} public void release(){}
}''')
    add('IHwBinder','package android.os; public interface IHwBinder {void transact(int c,HwParcel p,HwParcel q,int f);}')
    add('HwBinder','''package android.os;
public class HwBinder {
 public static String calls="";
 public static IHwBinder getService(String name,String instance,boolean retry){
  return (c,p,q,f)->{calls+=c;};
 }
}''')
    add('BluetoothAdapter','''package android.bluetooth;
public class BluetoothAdapter {
 public static int mode=21,conn=0;
 public static String calls="";
 public static BluetoothAdapter getDefaultAdapter(){return new BluetoothAdapter();}
 public int getState(){return 12;} public int getScanMode(){return mode;}
 public boolean setScanMode(int n){calls+=n;mode=n;return true;}
 public int getConnectionState(){return conn;}
 public int getProfileConnectionState(int id){return 0;}
 public boolean isDiscovering(){return false;}
}''')
    add('Mock','''import android.os.*; import android.bluetooth.BluetoothAdapter; import java.io.*;
public class Mock {
 static String client="launcher";
 static void cycle(int permit,boolean replace,String gps,String bt) throws Exception {
  HwBinder.calls=BluetoothAdapter.calls="";
  System.setIn(new InputStream(){
   int i;
   public int read(){
    if(i++==0)return permit;
    if(replace)ServiceManager.alive=false;
    return -1;
   }
  });
  AccGps.main(new String[]{"acc"});
  assert HwBinder.calls.equals(gps):HwBinder.calls;
  assert BluetoothAdapter.calls.equals(bt):BluetoothAdapter.calls;
  assert BluetoothAdapter.mode==21;
 }
 public static void main(String[] args) throws Exception {
  cycle(-1,false,"","");
  cycle(65,false,"32","2021");
  BluetoothAdapter.conn=2;
  cycle(65,false,"32","");
  client="other"; cycle(65,false,"","");
  BluetoothAdapter.conn=0; cycle(65,false,"","2021");
  client="headunit"; cycle(65,true,"3","2021");
  System.out.println(" 6 simulated lease cases passed");
 }
}''')
    subprocess.run(['javac','--release','8','-d',tmp,*files],check=True)
    subprocess.run(['java','-ea','-cp',tmp,'Mock'],check=True,timeout=12)
