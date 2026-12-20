from pathlib import Path
exec(Path('../base35.py').read_text())
p=src/'location/GnssLocationProvider.java'
s=p.read_text()
replace('    private boolean mYtRetried;', '''    private boolean mYtRetried;
    private static final long YT_ACQUIRE_MS = 180000L;
    private int mYtSvCount;
    private int mYtSvPeak;
    private int mYtTimeInjections;
    private boolean mYtStandalone;''')
assert s.count('45000L') == 3
s=s.replace('45000L','YT_ACQUIRE_MS')
replace('            mPositionMode = getSuplMode(agpsEnabled);','''            // The head unit normally has no SIM or cellular SUPL bearer.
            // Keep emergency, ignored-settings and SIM-equipped requests intact.
            mPositionMode = getSuplMode(agpsEnabled);
            mYtStandalone = false;
            if (mPositionMode != GPS_POSITION_MODE_STANDALONE
                    && !mNIHandler.getInEmergency() && mProviderRequest != null
                    && !mProviderRequest.locationSettingsIgnored) {
                TelephonyManager tm = mContext.getSystemService(TelephonyManager.class);
                if (tm != null && tm.getSimState() == TelephonyManager.SIM_STATE_ABSENT) {
                    mPositionMode = GPS_POSITION_MODE_STANDALONE;
                    mYtStandalone = true;
                }
            }
            mYtSvCount = mYtSvPeak = 0;''')
replace('        if (mStarted && info.mSvCount > 0) mYtLastSignal = SystemClock.uptimeMillis();','''        if (mStarted) {
            mYtSvCount = info.mSvCount;
            mYtSvPeak = Math.max(mYtSvPeak, info.mSvCount);
            if (info.mSvCount > 0) mYtLastSignal = SystemClock.uptimeMillis();
        }''')
replace('        native_inject_time(time, timeReference, uncertainty);','''        mYtTimeInjections++;
        native_inject_time(time, timeReference, uncertainty);''')
replace('        s.append("  ytGpsRecoveries=")',r'''        s.append("  ytSvCount=").append(mYtSvCount).append(" ytSvPeak=").append(mYtSvPeak)
                .append(" ytTimeInjections=").append(mYtTimeInjections)
                .append(" ytStandaloneFallback=").append(mYtStandalone)
                .append(" ytPositionMode=").append(mPositionMode).append('\n');
        s.append("  ytGpsRecoveries=")''')
p.write_text(s)
