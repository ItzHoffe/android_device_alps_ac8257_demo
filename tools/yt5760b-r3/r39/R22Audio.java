import java.io.FileDescriptor;
import java.io.IOException;
import java.lang.reflect.Method;

// Android 10, stock XYAuto ADAU1701 ABI. No wakelock, GPIO or settings writes.
public final class R22Audio {
    static final int MUSIC = 3, LOCAL = 2 | 4 | 8;
    // Factory libadau adau_vol at the observed factory amp offset (100).
    // Piecewise centi-dB. VolTovalue uses 2^(dB/6) truncated to Q5.23.
    static int stockGain(int step) {
        if (step <= 0 || step > 63) return 0;
        int db100 = step <= 5  ? -5770 + 300 * step
                  : step <= 10 ? -4270 + 200 * (step - 5)
                  : step <= 15 ? -3270 + 100 * (step - 10)
                  : step <= 50 ? -2770 + 60 * (step - 15)
                  :               -670 + 26 * (step - 50);
        return (int)(8388608.0 * StrictMath.pow(2.0, db100 / 600.0));
    }
    static final int MAX_STOCK = stockGain(63);
    // Keep the previous cap if Android still uses its old 15-step scale.
    static final int LIMIT = 0x000ec1ce;
    static int desired(boolean active, int devices, boolean master, boolean muted,
                       int index, int max) {
        if (!active || master || muted || devices == 0 || (devices & ~LOCAL) != 0
            || index <= 0 || max <= 0 || index > max) return 0;
        if (max == 63) return stockGain(index);
        // Unknown scales retain the conservative normalized fallback.
        // R23B: compensate part of the second attenuation on the 15-step
        // media route. Keep zero, the measured step 5 and all higher gains.
        if (max == 15 && index < 5) {
            int tenths = index == 1 ? 12 : index == 2 ? 24 : index == 3 ? 36 : 47;
            return (int)((long)LIMIT * tenths / 150);
        }
        return (int)((long)LIMIT * index / max);
    }
    static byte[] packet(int gain) {
        if (gain < 0 || gain > MAX_STOCK) throw new IllegalArgumentException();
        return new byte[]{0x56,0,0,(byte)(gain>>16),(byte)(gain>>8),(byte)gain,0,0,0,0};
    }
    interface Port {
        void mute(boolean on) throws Exception;
        void gain(int g) throws Exception;
    }
    static final class State {
        int applied = -1;
        void apply(Port device, int wanted, boolean resumed) throws Exception {
            if (resumed) applied = -1;
            if (wanted == applied) return;
            try {
                if (wanted == 0 || applied < 0) device.mute(true);
                // R21 retains gain while DSP-muted. Unmute commits it and gates the amp.
                device.gain(wanted);
                if (wanted > 0 && applied <= 0) device.mute(false);
                applied = wanted;
            } catch (Exception e) {
                applied = -1;
                try { device.mute(true); } catch (Exception ignored) {}
                throw e;
            }
        }
    }
    static final class Dsp implements Port {
        final Class<?> os = Class.forName("android.system.Os");
        final Class<?> ref = Class.forName("android.system.Int32Ref");
        final Method ioctl = os.getMethod("ioctlInt", FileDescriptor.class,int.class,ref);
        final Method write = os.getMethod("write", FileDescriptor.class,byte[].class,int.class,int.class);
        final FileDescriptor fd;
        Dsp() throws Exception {
            fd = (FileDescriptor)os.getMethod("open",String.class,int.class,int.class)
                .invoke(null,"/dev/adau1701",1,0);
        }
        public void mute(boolean on) throws Exception {
            Object value = ref.getConstructor(int.class).newInstance(0);
            int ret = (Integer)ioctl.invoke(null,fd,on ? 0xc0045667 : 0xc0045668,value);
            if (ret != 0) throw new IOException("mute ioctl " + ret);
        }
        public void gain(int g) throws Exception {
            if ((Integer)write.invoke(null,fd,packet(g),0,10) != 10)
                throw new IOException("short gain write");
        }
        void close() throws Exception { os.getMethod("close",FileDescriptor.class).invoke(null,fd); }
    }
    static final class Audio {
        final Class<?> sys = Class.forName("android.media.AudioSystem");
        final Class<?> api = Class.forName("android.media.IAudioService");
        final Method active = sys.getMethod("isStreamActive",int.class,int.class);
        final Method route = sys.getMethod("getDevicesForStream",int.class);
        final Method master = api.getMethod("isMasterMute");
        final Method muted = api.getMethod("isStreamMute",int.class);
        final Method volume = api.getMethod("getStreamVolume",int.class);
        final Method maximum = api.getMethod("getStreamMaxVolume",int.class);
        final Object audio;
        Audio() throws Exception {
            Object binder = Class.forName("android.os.ServiceManager").getMethod("getService",String.class)
                .invoke(null,"audio");
            audio = Class.forName("android.media.IAudioService$Stub")
                .getMethod("asInterface",Class.forName("android.os.IBinder")).invoke(null,binder);
            if (audio == null) throw new IOException("audio unavailable");
        }
        int sample() throws Exception {
            if (!(Boolean)active.invoke(null,MUSIC,0)) return 0;
            return desired(true,(Integer)route.invoke(null,MUSIC),(Boolean)master.invoke(audio),
                (Boolean)muted.invoke(audio,MUSIC),(Integer)volume.invoke(audio,MUSIC),
                (Integer)maximum.invoke(audio,MUSIC));
        }
    }
    public static void main(String[] args) throws Exception {
        Method elapsed = Class.forName("android.os.SystemClock").getMethod("elapsedRealtime");
        State state = new State();
        Dsp dsp = null;
        Audio audio = null;
        long last = 0;
        int errors = 0;
        for (;;) {
            int delay = 300;
            try {
                if (dsp == null) dsp = new Dsp();
                if (audio == null) audio = new Audio();
                long now = (Long)elapsed.invoke(null);
                int wanted = audio.sample();
                boolean refresh = now-last > 1000;
                int previous = state.applied;
                state.apply(dsp,wanted,refresh);
                if (previous != wanted || refresh)
                    System.err.println("R22 media gain=" + wanted + " refresh=" + refresh);
                last = now;
                errors = 0;
                if (wanted > 0) delay = 120;
            } catch (Exception e) {
                if (dsp != null) {
                    try { dsp.mute(true); } catch (Exception ignored) {}
                    try { dsp.close(); } catch (Exception ignored) {}
                }
                dsp = null;
                audio = null;
                state.applied = -1;
                if (++errors == 1 || errors % 60 == 0) e.printStackTrace();
                delay = errors < 8 ? 250 : 1000;
            }
            Thread.sleep(delay);
        }
    }
}
