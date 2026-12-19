public final class Curve {
 public static void main(String[] args) {
  for(int max=1;max<=100;max++)for(int i=0;i<=max;i++){
   int old=(int)((long)R22Audio.LIMIT*i/max);
   int g=R22Audio.desired(true,8,false,false,i,max);
   if(max!=15||i==0||i>=5)assert g==old;
   else {assert g>old && g<=old*1.201;System.out.println(i+" "+old+" -> "+g);}
   assert R22Audio.desired(true,8,false,true,i,max)==0;
  }
 }
}
