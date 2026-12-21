"""Run against the patched LineageOS 18.1 PowerManagerService.java."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]).read_text()
def method(signature):
    start = source.index('    private ' + signature)
    return source[start:source.index('\n    }', start)+6]

methods = '\n'.join(method(s) for s in (
    'boolean bezelFollowsDisplay()', 'static float bezelLevel(',
    'static boolean isValidBrightness(', 'static boolean isValidButtonOrKeyboardBrightness('))
with tempfile.TemporaryDirectory() as work:
    java = Path(work)/'Levels.java'
    java.write_text('''class Levels {
    static class PowerManager {
        static final float BRIGHTNESS_MAX=1, BRIGHTNESS_MIN=0, BRIGHTNESS_OFF_FLOAT=-1;
    }
    static class DisplayPowerRequest { static final int POLICY_BRIGHT=3, POLICY_DIM=2; }
    boolean YT_BEZEL, mButtonLightOnKeypressOnly;
    int mButtonTimeout;
''' + methods + '''
    public static void main(String[] args) {
        Levels l = new Levels();
        assert !l.bezelFollowsDisplay();
        l.YT_BEZEL=true;
        assert l.bezelFollowsDisplay();
        l.mButtonTimeout=5000;
        assert !l.bezelFollowsDisplay();
        l.mButtonTimeout=0;
        l.mButtonLightOnKeypressOnly=true;
        assert !l.bezelFollowsDisplay();
        int n=0;
        for(int p=0;p<=4;p++) for(boolean awake:new boolean[]{false,true})
        for(boolean near:new boolean[]{false,true})
        for(float override:new float[]{Float.NaN,-1,0,0.2f,1,2})
        for(float value:new float[]{Float.NaN,-1,0,0.5f,1,2}) {
            float v=override>=0 && override<=1 ? override : value;
            float expected=awake && !near && (p==2 || p==3) && v>0 && v<=1 ? v : -1;
            assert bezelLevel(awake,p,near,override,value)==expected;
            n++;
        }
        System.out.println("PASS "+n+" Android 11 levels and timeout gates");
    }
}''')
    subprocess.run(['javac',str(java)],check=True)
    subprocess.run(['java','-ea','-cp',work,'Levels'],check=True)
