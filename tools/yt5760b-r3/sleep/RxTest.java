public class RxTest {
 static String idle="curState=InactiveState";
 static long[] ev(long c) { return new long[]{0,0,c,0}; }
 public static void main(String[] args) {
   for(int rate=0;rate<=50;rate++) {
     R48Drain d=new R48Drain();
     for(int t=0;t<=10000;t+=200)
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
   System.out.println("R61 PASS sustained RX, single dispatch, counter reset, live groups, missing samples, transient traffic and deadline");
 }
}
