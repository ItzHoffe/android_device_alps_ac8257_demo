from pathlib import Path
import subprocess
s=Path('PowerManagerService.java').read_text()
a=s.index('    private boolean bezelFollowsDisplay()')
b=s.index('    private int mButtonTimeout;',a)
methods=s[a:b]
assert 'YT5760B_BEZEL && !mButtonLightOnKeypressOnly ? 0 : DEFAULT_BUTTON_ON_DURATION' in s
assert 'mDisplayPowerRequest.policy = getDesiredScreenPolicyLocked();\n            if (bezelFollowsDisplay())' in s
Path('TestBezel.java').write_text('''class TestBezel {
    static class DisplayPowerRequest { static final int POLICY_BRIGHT=3, POLICY_DIM=2; }
    boolean YT5760B_BEZEL,mButtonLightOnKeypressOnly;
    int mButtonTimeout;
'''+methods+'''
    public static void main(String[] args) {
        TestBezel b=new TestBezel();
        assert !b.bezelFollowsDisplay();
        b.YT5760B_BEZEL=true;
        assert b.bezelFollowsDisplay();
        b.mButtonTimeout=5000;
        assert !b.bezelFollowsDisplay();
        b.mButtonTimeout=0;b.mButtonLightOnKeypressOnly=true;
        assert !b.bezelFollowsDisplay();
        int n=0;
        for(int p=0;p<=4;p++) for(boolean awake:new boolean[]{false,true})
        for(boolean prox:new boolean[]{false,true}) for(int override:new int[]{-1,0,50})
        for(int level:new int[]{0,128,255}) {
            int want=awake && !prox && (p==2 || p==3)?(override<0?level:override):0;
            assert bezelLevel(awake,p,prox,override,level)==want;
            n++;
        }
        System.out.println("PASS "+n+" display combinations and board, timeout, keypress gates");
    }
}''')
subprocess.run(['javac','TestBezel.java'],check=True)
subprocess.run(['java','-ea','TestBezel'],check=True)
