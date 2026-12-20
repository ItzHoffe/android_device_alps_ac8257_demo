from pathlib import Path as P
import subprocess
w=P('merged/external/wpa_supplicant_8/src')
s=(w/'drivers/driver_nl80211_event.c').read_text()
c=(w/'common/ieee802_11_common.c').read_text()
def fn(s,sig):
 a=s.index(sig)
 return s[a:s.index('\n}',a)+2]+'\n'
f=fn(c,'enum hostapd_hw_mode ieee80211_freq_to_channel_ext(')
u=fn(c,'enum hostapd_hw_mode ieee80211_freq_to_chan(')
a=fn(s,'static int yt_acs_channel(')
src="""#include <assert.h>
#include <stdint.h>
#include <stdio.h>
typedef uint8_t u8;
typedef uint32_t u32;
struct nlattr {unsigned len; unsigned data;};
#define nla_len(a) ((a)->len)
#define nla_get_u8(a) ((u8)((a)->data))
#define nla_get_u32(a) ((a)->data)
enum hostapd_hw_mode {HOSTAPD_MODE_IEEE80211A,HOSTAPD_MODE_IEEE80211B,HOSTAPD_MODE_IEEE80211G,HOSTAPD_MODE_IEEE80211AD,NUM_HOSTAPD_MODES};
enum {VHT_CHANWIDTH_USE_HT,VHT_CHANWIDTH_80MHZ,VHT_CHANWIDTH_160MHZ,VHT_CHANWIDTH_80P80MHZ};
"""+f+u+a+"""
int main(void){
struct nlattr old={1,6},fq={4,2412},bad={2,0};
assert(yt_acs_channel(&old,0,0)==6);
assert(yt_acs_channel(&old,&fq,0)==6);
assert(yt_acs_channel(0,&fq,0)==1);
assert(yt_acs_channel(0,0,0)==-1);
assert(yt_acs_channel(&bad,0,0)==-1);
assert(yt_acs_channel(0,&bad,1)==-1);
fq.data=0;
assert(yt_acs_channel(0,&fq,0)==-1);
assert(yt_acs_channel(0,&fq,1)==0);
fq.data=5180;
assert(yt_acs_channel(0,&fq,0)==36);
fq.data=2413;
assert(yt_acs_channel(0,&fq,0)==-1);
puts("10 ACS channel checks passed");
}
"""
P('acs.c').write_text(src)
subprocess.run(['gcc','-Wall','-Werror','acs.c','-o','acs'],check=True)
subprocess.run(['./acs'],check=True)
