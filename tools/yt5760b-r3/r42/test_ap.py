from pathlib import Path
import subprocess
f='hardware/interfaces/wifi/1.3/default/wifi_chip.cpp'
s=Path('upper/'+f).read_text()
a=s.index('    const std::string ifname = "ap0";',s.index('WifiChip::createApIfaceInternal()'))
b=s.index('        LOG(ERROR)',a)
guard=s[a:b]
assert 'QcAddInterface' not in s[a:s.index('WifiChip::getApIfaceNamesInternal',b)]
src='''#include <string>
#include <cassert>
#include <iostream>
bool present;
int if_nametoindex(const char* n){assert(std::string(n)=="ap0");return present;}
bool findUsingName(bool used, const std::string& n){assert(n=="ap0");return used;}
std::string pick(bool ap_ifaces_,bool sta_ifaces_){
'''+guard+''' return ""; }
return ifname;
}
int main(){
for(int k=0;k<8;++k){present=k&1;assert(pick(k&2,k&4)==(k==1?"ap0":""));}
std::cout<<"8 AP selection cases passed"<<std::endl;
}
'''
Path('guard.cpp').write_text(src)
subprocess.run(['g++','-Wall','-Werror','guard.cpp','-o','guard'],check=True)
subprocess.run(['./guard'],check=True)
