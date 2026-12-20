from pathlib import Path
exec(Path('../base36.py').read_text())
# Do not terminate an acquisition that is already reporting SVs or fixes.
replace('private static final long YT_ACQUIRE_MS = 180000L;', '''private static final long YT_ACQUIRE_MS = 300000L;
    private float mYtPeakCn0;
    private int mYtEphemeris;
    private int mYtSeeds;

    private static boolean ytSeedAllowed(long age, float accuracy, boolean mock) {
        return !mock && age >= 0 && age <= 300000 && accuracy > 0 && accuracy <= 10000;
    }

    private void seedYtAcquisition() {
        if (!mYtStandalone || !mPowerManager.isInteractive() || mFixInterval > 5000) return;
        try {
            LocationManager lm = mContext.getSystemService(LocationManager.class);
            if (lm == null || !lm.isProviderEnabled(LocationManager.NETWORK_PROVIDER)) return;
            Location seed = lm.getLastKnownLocation(LocationManager.NETWORK_PROVIDER);
            if (seed == null || !seed.hasAccuracy() || seed.getElapsedRealtimeNanos() <= 0
                    || !LocationManager.NETWORK_PROVIDER.equals(seed.getProvider())) return;
            long age = SystemClock.elapsedRealtime() - seed.getElapsedRealtimeNanos() / 1000000L;
            if (ytSeedAllowed(age, seed.getAccuracy(), seed.isFromMockProvider())) {
                // Approximate acquisition assistance only. Never report this as a GNSS fix.
                handleUpdateLocation(seed);
                mYtSeeds++;
            }
        } catch (IllegalArgumentException | SecurityException unavailable) {
            // Network provider may be missing on a Google-free system.
        }
    }''')
replace('            mYtSvCount = mYtSvPeak = 0;', '''            mYtSvCount = mYtSvPeak = mYtEphemeris = 0;
            mYtPeakCn0 = 0;''')
replace('            mYtLastSignal = SystemClock.uptimeMillis();','''            seedYtAcquisition();
            mYtLastSignal = SystemClock.uptimeMillis();''')
replace('            mYtSvCount = info.mSvCount;', '''            mYtSvCount = info.mSvCount;
            mYtEphemeris = 0;
            for (int i = 0; i < info.mSvCount; i++) {
                if (info.mCn0s[i] > mYtPeakCn0) mYtPeakCn0 = info.mCn0s[i];
                if ((info.mSvidWithFlags[i] & GnssStatus.GNSS_SV_FLAGS_HAS_EPHEMERIS_DATA) != 0)
                    mYtEphemeris++;
            }''')
replace('        s.append("  ytSvCount=")',r'''        s.append("  ytPeakCn0=").append(mYtPeakCn0).append(" ytEphemeris=").append(mYtEphemeris)
                .append(" ytNetworkSeeds=").append(mYtSeeds).append('\n');
        s.append("  ytSvCount=")''')
p.write_text(s)
