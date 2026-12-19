import com.android.apksig.ApkVerifier;
import java.io.File;
import java.security.MessageDigest;
import java.util.HexFormat;
class Scan {
 public static void main(String[] args) throws Exception {
  for (String path : args) {
   var r=new ApkVerifier.Builder(new File(path)).setMinCheckedPlatformVersion(29).setMaxCheckedPlatformVersion(29).build().verify();
   if(!r.isVerified() || r.getSignerCertificates().size()!=1) {System.err.println(path+" "+r.isVerified()+" "+r.getSignerCertificates().size()+" "+r.getAllErrors()); if(!r.isVerified()) { System.out.println("UNVERIFIED "+path); continue; }}
   for (var cert:r.getSignerCertificates())
   System.out.println(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(cert.getEncoded()))+" "+path);
  }
 }
}
