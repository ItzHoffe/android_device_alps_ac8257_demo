public class Check implements R22Audio.Port {
    String calls="";
    int fail;
    public void mute(boolean on) throws Exception { calls+=on?"M":"U";check(); }
    public void gain(int g) throws Exception { calls+="G";check(); }
    void check() throws Exception { if (--fail==0) throw new Exception(); }
    void expect(String s){ assert s.equals(calls):calls; calls=""; }
    public static void main(String[] args) throws Exception {
        Check dev=new Check();
        R22Audio.State state=new R22Audio.State();
        int last=0;
        for(int i=1;i<=15;i++){
            int g=R22Audio.desired(true,8,false,false,i,15);
            assert g>last && g<=R22Audio.LIMIT;
            last=g;
            byte[] p=R22Audio.packet(g);
            assert p.length==10 && p[0]==86 && p[1]==0 && java.nio.ByteBuffer.wrap(p).getInt(2)==g;
        }
        assert last==0xec1ce;
        for(int mask:new int[]{0,128,256,16384,10|128})
            assert R22Audio.desired(true,mask,false,false,7,15)==0;
        for(int mask:new int[]{2,4,8}) {
            assert R22Audio.desired(true,mask,true,false,7,15)==0;
            assert R22Audio.desired(true,mask,false,true,7,15)==0;
            assert R22Audio.desired(false,mask,false,false,7,15)==0;
            assert R22Audio.desired(true,mask,false,false,0,15)==0;
            assert R22Audio.desired(true,mask,false,false,7,0)==0;
            assert R22Audio.desired(true,mask,false,false,7,15)>0;
        }
        state.apply(dev,0,true);dev.expect("MG");
        state.apply(dev,100,false);dev.expect("GU");
        state.apply(dev,100,false);dev.expect("");
        state.apply(dev,120,false);dev.expect("G");
        state.apply(dev,120,true);dev.expect("MGU");
        state.apply(dev,0,false);dev.expect("MG");
        state.apply(dev,0,true);dev.expect("MG");
        for(int i=1;i<=3;i++){
            dev.fail=i;
            try {state.apply(dev,123,true);throw new AssertionError();}
            catch(Exception ok){assert state.applied==-1 && dev.calls.endsWith("M");dev.calls="";}
            state.apply(dev,123,false);dev.expect("MGU");
        }
        System.out.println("PASS routes, volume, mute, idle, resume, duplicate suppression, failures and retry");
    }
}
