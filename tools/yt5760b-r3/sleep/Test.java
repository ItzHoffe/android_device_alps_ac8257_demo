public final class Test {
    public static void main(String[] args) {
        String p="  mWakefulness=Asleep\n  mWakefulnessChanging=false\n  PARTIAL_WAKE_LOCK              'HeadunitRevived::BootAutoStart' ACQ=-2m43s184ms LONG (uid=10093 pid=3280)\n";
        String uid=R23Quiet.findUid("package:org.librehu.headunit uid:10093\n");
        assert R23Quiet.asleep(p) && R23Quiet.held(p,uid);
        assert !R23Quiet.held(p,"1009") && !R23Quiet.held(p,"");
        assert !R23Quiet.held(p.replace("BootAutoStart","Projection"),uid);
        assert !R23Quiet.asleep(p.replace("Asleep","Awake"));
        assert !R23Quiet.asleep(p.replace("false","true"));
        assert R23Quiet.findUid("package:org.librehu.headunit.test uid:10093").isEmpty();
        String audio="  PARTIAL_WAKE_LOCK   'AudioMix' ACQ=-25s838ms (uid=1041 ws=WorkSource{10093})";
        assert R23Quiet.receiverAudio(audio,uid);
        assert !R23Quiet.receiverAudio(audio,"1009");
        assert !R23Quiet.receiverAudio(audio.replace("10093","10093, 10094"),uid);
        assert !R23Quiet.receiverAudio(audio.replace("10093","100930"),uid);
        assert !R23Quiet.receiverAudio(audio.replace("AudioMix","AudioIn"),uid);
        int n=0;
        for(int i=10;i<=16;i++)for(int j=0;j<=3;j++)for(int k=0;k<4;k++)
            if(R23Quiet.canCancel(k%2==1,i,j,k>=2))n++;
        assert n==1 && R23Quiet.canCancel(true,12,0,true);
        System.out.println("PASS power, exact receiver tag and UID, BT state gate (112 combinations)");
    }
}
