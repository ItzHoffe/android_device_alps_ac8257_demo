from pathlib import Path as P
import hashlib,stat,sys,os,xml.etree.ElementTree as ET
target=P(sys.argv[1])
changes={}
def sha(b):return hashlib.sha256(b).hexdigest()
def swap(rel,old,new):
 p=target/rel
 assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and os.getxattr(p,'security.selinux')
 assert new!=old
 if len(sys.argv)>2:
  assert p.read_bytes()==old
  p.write_bytes(new)
 assert p.read_bytes()==new
 changes[rel]=sha(new)
if target.name=='sys':
 for ext in ('jar','art','odex','vdex'):
  f='services.'+ext
  swap('system/framework/'+('' if ext=='jar' else 'oat/arm64/')+f,P('../r35',f).read_bytes(),P(f).read_bytes())
else:
 assert target.name=='ven'
 for rel,f in [('vendor_sepolicy.cil','vendor.cil'),('precompiled_sepolicy','policy.bin')]:
  swap('etc/selinux/'+rel,P('../r35',f).read_bytes(),P(f).read_bytes())
 key=b'vendor.mtk.omxvdec.USANWInMetadata'
 decoder=(target/'lib/libMtkOmxVdecEx.so').read_bytes()
 assert sha(decoder)=='fd714656ed3d869ec7b29c3bac4a16d3e82975225b088f281dd6350d5d628121'
 assert key+b'\0' in decoder
 for rel,h,suffix in [
  ('build.prop','e9cd7950be54617909754047148891a399f4aaec80ae0fd650a873376ec27f35',b'=1'),
  ('etc/selinux/vendor_property_contexts','d15ea13c1230f5b8bdcc3701b7be74dd9ac960e8652b51b2a53bd02f510e6ad7',b' u:object_r:vendor_yt36_anw_prop:s0 exact bool')]:
  old=((target if len(sys.argv)>2 else P('original'))/rel).read_bytes()
  assert sha(old)==h and key not in old
  swap(rel,old,old+b'\n'+key+suffix+b'\n')
if len(sys.argv)==2:exec(P('manifest.inc').read_text())
