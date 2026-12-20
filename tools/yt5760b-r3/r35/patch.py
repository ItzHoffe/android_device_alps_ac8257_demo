from pathlib import Path
exec(Path('../base34.py').read_text())
p=src/'location/GnssLocationProvider.java'
s=p.read_text()
def replace(before, after):
    global s
    assert s.count(before)==1, before
    s=s.replace(before,after)
replace('    private boolean mStarted;', '''    private boolean mStarted;
    // Handler uptime only. Never wake the vehicle for acquisition retries.
    private long mYtLastSignal;
    private long mYtLastTimeRequest = -600000L;
    private int mYtRecoveries;
    private boolean mYtRetried;
    private final Runnable mYtWatch = this::checkYtReceiver;

    private void checkYtReceiver() {
        if (!mStarted || !isGpsEnabled() || mShutdown || mYtRetried) return;
        long silent = SystemClock.uptimeMillis() - mYtLastSignal;
        if (silent < 45000L) {
            mHandler.postDelayed(mYtWatch, 45000L - silent);
            return;
        }
        if (!mPowerManager.isInteractive() || mNIHandler.getInEmergency()
                || mProviderRequest == null || mProviderRequest.locationSettingsIgnored
                || !mProviderRequest.reportLocation || mFixInterval > 5000) return;
        // A visible satellite stream, even without a fix, is never interrupted.
        mYtRecoveries++;
        stopNavigating();
        startNavigating();
        mYtRetried = true;
        mHandler.removeCallbacks(mYtWatch);
    }''')
replace('            // reset SV count to zero\n            updateStatus(LocationProvider.TEMPORARILY_UNAVAILABLE);\n            mLocationExtras.reset();\n            mFixRequestTime = SystemClock.elapsedRealtime();','''            updateStatus(LocationProvider.TEMPORARILY_UNAVAILABLE);
            mLocationExtras.reset();
            mFixRequestTime = SystemClock.elapsedRealtime();
            mYtLastSignal = SystemClock.uptimeMillis();
            mYtRetried = false;
            mHandler.removeCallbacks(mYtWatch);
            mHandler.postDelayed(mYtWatch, 45000L);
            if (mPowerManager.isInteractive() && mFixRequestTime - mYtLastTimeRequest >= 600000L) {
                mYtLastTimeRequest = mFixRequestTime;
                requestUtcTime();
            }''')
replace('    private void stopNavigating() {','''    private void stopNavigating() {
        mHandler.removeCallbacks(mYtWatch);''')
replace('    private void handleReportSvStatus(SvStatusInfo info) {','''    private void handleReportSvStatus(SvStatusInfo info) {
        if (mStarted && info.mSvCount > 0) mYtLastSignal = SystemClock.uptimeMillis();''')
replace('        mLastFixTime = SystemClock.elapsedRealtime();','''        mLastFixTime = SystemClock.elapsedRealtime();
        if (mStarted && hasLatLong) mYtLastSignal = SystemClock.uptimeMillis();''')
replace('        s.append("  ytAccLease=")',r'''        s.append("  ytGpsRecoveries=").append(mYtRecoveries).append('\n');
        s.append("  ytAccLease=")''')
p.write_text(s)
edit('NewNetworkTimeUpdateService.java',[
('        registerForTelephonyIntents();','''        // Migrate this unit once. Subsequent manual time choices win.
        final android.content.ContentResolver resolver = mContext.getContentResolver();
        final String migrated = "yt5760b_network_time_initialized";
        if (Settings.Global.getInt(resolver, migrated, 0) == 0) {
            if (isAutomaticTimeRequested()
                    || Settings.Global.putInt(resolver, Settings.Global.AUTO_TIME, 1)) {
                Settings.Global.putInt(resolver, migrated, 1);
            }
        }
        registerForTelephonyIntents();''')])
