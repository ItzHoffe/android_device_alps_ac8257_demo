public class RxTest {
 static String idle="curState=InactiveState";
 static long[] ev(long c) { return new long[]{0,0,c,0}; }
 public static void main(String[] args) {
   for(int rate=0;rate<=50;rate++) {
     R48Drain d=new R48Drain();
     for(int t=0;t<=2000;t+=200)
       assert d.needsPause(idle,t,ev(1000+t*rate/1000))==(t==2000 && rate>=4);
   }
   for(int k=0;k<6;k++){
     R48Drain d=new R48Drain();
     assert !d.needsPause(idle,0,ev(1770));
     assert !d.needsPause(idle,1000,ev(1778));
     assert !d.needsPause(k==0?"curState=GroupCreatedState":k==1?idle+"\ngroupFormed: true":idle,k==2?6000:k==3?4000:2000,k==4?null:ev(k==5?0:1786));
   }
   R48Drain d=new R48Drain();
   for(int t=0;t<=6000;t+=200)assert !d.needsPause(idle,t,ev(t<600?0:100));
   // Model a late Wi-Fi Direct teardown followed by ~8 BT events/s.
   for (int teardown:new int[]{0,3400,5500,7842,8300,8301,10000}) {
     d=new R48Drain();
     for (int t=0;t<teardown;t+=200)
       assert !d.needsPause("curState=GroupCreatedState",t,ev(t*8/1000));
     assert !d.needsPause(idle,teardown,ev(100));
     assert !d.needsPause(idle,teardown+1000,ev(108));
     assert d.needsPause(idle,teardown+2000,ev(116))==(teardown<=8300);
   }
   for (int width:new int[]{900,1000,1250,1800,2000}) {
     for(int count=0;count<=16;count++) {
       d=new R48Drain();
       assert !d.needsPause(idle,0,ev(0));
       assert !d.needsPause(idle,width,ev(count));
       assert d.needsPause(idle,width*2,ev(count*2))==(count*1000>=4*width);
     }
   }
   d=new R48Drain();
   assert !d.needsPause(idle,0,ev(100));
   assert !d.needsPause(idle,1000,ev(108));
   assert !d.needsPause(idle,1400,ev(114));
   assert !d.needsPause(idle,1600,ev(110)); // reset above the window baseline
   assert !d.needsPause(idle,2600,ev(118));
   assert d.needsPause(idle,3600,ev(126));

   d=new R48Drain();
   assert !d.bridgeReady(idle,0,ev(0));
   assert !d.bridgeReady(idle,2000,new long[]{0,0,4,4});
   assert !d.bridgeReady(idle,2300,null);
   assert !d.bridgeReady(idle,2400,ev(5));
   assert !d.bridgeReady(idle,3399,ev(5));
   assert d.bridgeReady(idle,3400,ev(5));
   d=new R48Drain();
   assert !d.bridgeReady(idle,0,null);
   assert d.bridgeReady(idle,2200,null);
   System.out.println("R62 PASS delayed teardown, RX rates, counter resets and missing samples");
 }
}
