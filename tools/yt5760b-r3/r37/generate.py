from pathlib import Path as P
import re
def prev(n):return P('../r36/'+n).read_text()
s=prev('verify.py').replace('../r35','../r36').split(' key=b')[0]
s+=r''' def current(rel,expected):
  b=((target if len(sys.argv)>2 else P('original'))/rel).read_bytes()
  assert sha(b)==expected
  return b
 rel='etc/init/hw/init.ac8257.rc'
 b=current(rel,'cc057cbb705a734b6592f8f37e74e40f34dfda6c8be7d7a1f842154cb65c6464')
 assert b.count(b'chmod 0660 /dev/sw_sync')==1
 swap(rel,b,b.replace(b'chmod 0660 /dev/sw_sync',b'chmod 0666 /dev/sw_sync'))
 rel='build.prop'
 b=current(rel,'e89a637810c7d84214b9c7b34d7b06236f60761e1ae808dab47142e8b21d43a6')
 assert b'vendor.mtk.vdec.waitkeyframeforplay=1' in b
 swap(rel,b,b.replace(b'vendor.mtk.omxvdec.USANWInMetadata=1',b'vendor.mtk.omxvdec.USANWInMetadata=0'))
 rel='etc/selinux/vendor_property_contexts'
 b=current(rel,'6f6951babed91439580e148b3b7d4ff440ab602be81af5ea0ef652b9c570c3d8')
 swap(rel,b,b+b'\nvendor.mtk.vdec.waitkeyframeforplay u:object_r:vendor_yt37_keyframe_prop:s0 exact bool\n')
 assert sha((target/'lib/libMtkOmxVdecEx.so').read_bytes())=='fd714656ed3d869ec7b29c3bac4a16d3e82975225b088f281dd6350d5d628121'
if len(sys.argv)==2:exec(P('manifest.inc').read_text())
'''
P('verify.py').write_text(s)
s=prev('test.py').replace('180000','300000').replace('181000','301000').replace('179000','299000')
s=s.replace('class Test35 {','class Test35 {\\n""" + s[s.index("    private static boolean ytSeedAllowed"):s.index("    private void seedYtAcquisition")] + """')
s=s.replace('main(String[] args){','''main(String[] args){
        assert ytSeedAllowed(300000,10000,false);
        assert !ytSeedAllowed(300001,20,false) && !ytSeedAllowed(-1,20,false);
        assert !ytSeedAllowed(5,20,true) && !ytSeedAllowed(5,Float.NaN,false);
        assert !ytSeedAllowed(1,0,false) && !ytSeedAllowed(1,10001,false);''')
P('test.py').write_text(s)
s=prev('prepare.py').replace('R36','R37').replace('R35','R36').replace('../r35','../r36')
s=re.sub(r'assert hashes==.*','assert hashes=='+repr([x.split()[0] for x in P('R36.sha256').read_text().splitlines()]),s)
P('prepare.py').write_text(s)
