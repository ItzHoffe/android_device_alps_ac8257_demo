from pathlib import Path as P
import subprocess as sp,zipfile
f=P('merged/frameworks/base/services/core/java/com/android/server')
g=(f/'location/GnssLocationProvider.java').read_text()
l=(f/'LocationManagerService.java').read_text()
assert 'Binder.getCallingUid() != 0' in l
assert 'yt5760b.acc.lease' in l and 'yt5760b.acc.lease' in P('AccGps.java').read_text()
assert 'if (mPowerManager.isInteractive()) endAccLease(mAccToken);' in g
assert 'native_cleanup();' in g and 'stopNavigating();' in g
assert 'HwBinder' not in P('AccGps.java').read_text()
lease=g[g.index('    private android.os.IBinder mAccToken;'):g.index('\n    }',g.index('    public boolean accLease'))+6].replace('android.os.IBinder','Token')
decision=g[g.index('        enabled &= !mDisableGpsForPowerManager;'):g.index('        if (enabled == isGpsEnabled())')]
clients=l[l.index('            boolean eligible = records != null && !records.isEmpty();',l.index('// Check all clients')):l.index('            mAccGnss.setAccClients(eligible);')]
radio=P('AccGps.java').read_text().split('    static boolean idle(')[1].split('    static final class Radio')[0]
test="""
import java.util.*;
public class Test34 {
 static class RemoteException extends Exception {}
 static class Token {
  interface DeathRecipient {void binderDied();}
  DeathRecipient d;
  boolean dead;
  void linkToDeath(DeathRecipient r,int flags)throws RemoteException {if(dead)throw new RemoteException();d=r;}
  void unlinkToDeath(DeathRecipient r,int flags){assert r==d;d=null;}
 }
 static class UpdateRecord {
  UpdateRecord mReceiver=this,mCallerIdentity=this;
  String mPackageName;
  UpdateRecord(String p){mPackageName=p;}
 }
 static boolean eligible(List<UpdateRecord> records){
"""+clients+"""
 return eligible;
 }
 Test34 mHandler=this,mPowerManager=this,mProviderRequest=this;
 boolean mShutdown,interactive,locationSettingsIgnored,mDisableGpsForPowerManager;
 boolean reportLocation=true,user=true,active=true;
 boolean post(Runnable r){r.run();return true;}
 boolean isInteractive(){return interactive;}
 void updateRequirements(){}
 void updateEnabled(){boolean enabled=user;
"""+decision+"""
 active=enabled;
 }
"""+lease+"""
 static boolean idle("""+radio+"""
 public static void main(String[] args){
  assert !eligible(Collections.emptyList());
  List<UpdateRecord> people=new ArrayList<>();
  for(String p:new String[]{"launcher","service","headunit"})people.add(new UpdateRecord("org.librehu."+p));
  assert eligible(people);
  people.add(new UpdateRecord("org.librehu.headunit.other"));assert !eligible(people);
  Test34 t=new Test34(); Token a=new Token(),b=new Token();
  t.setAccClients(true);t.interactive=true;t.accLease(a,true);assert t.active && a.d==null;
  t.interactive=false;t.accLease(a,true);assert !t.active;
  t.locationSettingsIgnored=true;t.updateEnabled();assert t.active;
  t.locationSettingsIgnored=false;t.updateEnabled();assert !t.active;
  t.setAccClients(false);assert t.active;t.setAccClients(true);assert !t.active;
  Token.DeathRecipient stale=a.d;
  t.accLease(b,true);stale.binderDied();t.accLease(a,false);assert !t.active;
  b.d.binderDied();assert t.active;
  t.accLease(a,true);t.accLease(a,false);assert t.active;
  t.user=false;t.accLease(b,true);t.accLease(b,false);assert !t.active;
  t.user=true;t.updateEnabled();a.dead=true;t.accLease(a,true);assert t.active;
  t.mShutdown=true;t.accLease(b,true);assert b.d==null;
  assert idle(12,0,21,false,new int[4]);
  assert !idle(12,2,21,false,new int[4]);
  assert !idle(12,0,21,true,new int[4]);
  assert !idle(12,0,21,false,new int[]{0,1,0,0});
  System.out.println("ACC lease, client guards, emergency override, retry, death, ON, Bluetooth guards passed");
 }
}
"""
P('Test34.java').write_text(test)
sp.run(['javac','Test34.java'],check=True)
sp.run(['java','-ea','Test34'],check=True)
with zipfile.ZipFile('services.jar') as z:
 assert z.testzip() is None
 data=b''.join(z.read(n) for n in z.namelist() if n.endswith('.dex'))
 assert b'yt5760b.acc.lease' in data and b'ytAccLease=' in data
