from pathlib import Path
src=Path('frameworks/base/services/core/java/com/android/server')
def edit(rel,mods):
 p=src/rel
 s=(Path('../tree')/p).read_text()
 for old,new in mods:
  assert s.count(old)==1,old
  s=s.replace(old,new)
 p.write_text(s)
edit('LocationManagerService.java',[
('    private GnssStatusListenerHelper mGnssStatusProvider;', '''    private GnssLocationProvider mAccGnss;
    private GnssStatusListenerHelper mGnssStatusProvider;'''),
('            gnssProviderManager.attachLocked(gnssProvider);','''            mAccGnss = gnssProvider;
            gnssProviderManager.attachLocked(gnssProvider);'''),
('        provider.setRequestLocked(providerRequest, worksource);','''        // Check all clients, including slower requests omitted from WorkSource.
        if (mAccGnss != null && GPS_PROVIDER.equals(provider.getName())) {
            boolean eligible = records != null && !records.isEmpty();
            if (eligible) {
                for (UpdateRecord r : records) {
                    String pkg = r.mReceiver.mCallerIdentity.mPackageName;
                    if (!"org.librehu.headunit".equals(pkg) && !"org.librehu.service".equals(pkg)
                            && !"org.librehu.launcher".equals(pkg)) {
                        eligible = false;
                        break;
                    }
                }
            }
            mAccGnss.setAccClients(eligible);
        }
        provider.setRequestLocked(providerRequest, worksource);'''),
('            LocationProvider provider = getLocationProviderLocked(providerName);\n            if (provider != null) {\n                provider.sendExtraCommandLocked(command, extras);','''            if ("yt5760b.acc.lease".equals(command)) {
                if (Binder.getCallingUid() != 0 || !GPS_PROVIDER.equals(providerName)
                        || mAccGnss == null || extras == null) return false;
                IBinder token = extras.getBinder("lease");
                return token != null && mAccGnss.accLease(token, extras.getBoolean("off"));
            }
            LocationProvider provider = getLocationProviderLocked(providerName);
            if (provider != null) {
                provider.sendExtraCommandLocked(command, extras);''')])
edit('location/GnssLocationProvider.java',[
('    private boolean mDisableGpsForPowerManager = false;', '''    private boolean mDisableGpsForPowerManager = false;

    // Serialized on the GNSS handler. The worker's death also ends the lease.
    private android.os.IBinder mAccToken;
    private android.os.IBinder.DeathRecipient mAccDeath;
    private boolean mAccClients;

    public void setAccClients(boolean eligible) {
        mHandler.post(() -> {
            if (mAccClients == eligible) return;
            mAccClients = eligible;
            if (mAccToken != null) {
                updateEnabled();
                updateRequirements();
            }
        });
    }

    private void endAccLease(android.os.IBinder token) {
        if (token == null || token != mAccToken) return;
        try {
            token.unlinkToDeath(mAccDeath, 0);
        } catch (java.util.NoSuchElementException alreadyDead) {
            // Death notification won the race with ACC ON.
        }
        mAccToken = null;
        mAccDeath = null;
        updateEnabled();
        updateRequirements();
    }

    public boolean accLease(android.os.IBinder token, boolean off) {
        return mHandler.post(() -> {
            if (!off) {
                endAccLease(token);
                return;
            }
            if (token == mAccToken || mPowerManager.isInteractive() || mShutdown) return;
            android.os.IBinder.DeathRecipient death = () -> mHandler.post(() -> endAccLease(token));
            try {
                token.linkToDeath(death, 0);
            } catch (RemoteException dead) {
                return;
            }
            if (mAccToken != null) endAccLease(mAccToken);
            mAccToken = token;
            mAccDeath = death;
            updateEnabled();
            updateRequirements();
        });
    }'''),
('    private void updateLowPowerMode() {','''    private void updateLowPowerMode() {
        if (mPowerManager.isInteractive()) endAccLease(mAccToken);'''),
('        enabled &= !mDisableGpsForPowerManager;', '''        enabled &= !mDisableGpsForPowerManager;
        // Keep the existing emergency override below and the user's location setting.
        if (mAccToken != null && mAccClients && !mPowerManager.isInteractive()) enabled = false;'''),
('        s.append("  mDisableGpsForPowerManager=")', '''        s.append("  ytAccLease=").append(mAccToken != null).append(" libreHuOnly=")
                .append(mAccClients).append(" gpsEnabled=").append(isGpsEnabled()).append('\\n');
        s.append("  mDisableGpsForPowerManager=")''')])
