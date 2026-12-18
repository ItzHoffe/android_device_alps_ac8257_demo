#include "standby.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    unsigned tests=0;
    const unsigned char valid[][6]={{90,165,3,18,4,234},{90,165,3,18,3,235},
        {90,165,3,5,16,235},{90,165,3,18,13,225}};
    const enum acc_event expect[]={ACC_ON,ACC_OFF,STANDBY_REQUEST,ACC_QUERY};
    for (unsigned k=0;k<4;k++) {
        for (int i=0;i<6;i++) for (int j=0;j<256;j++) {
            if (j==valid[k][i]) continue;
            struct xyauto_frame f={0};
            for (int n=0;n<6;n++) assert(xyauto_feed(&f,n==i?j:valid[k][n])==ACC_NO_EVENT);
            tests++;
        }
        for (unsigned len=8;len<=201;len++) {
            unsigned char packet[204]={90,165,len};
            memcpy(packet+4,valid[k],6);
            unsigned char sum=0;
            for(unsigned j=3;j<len+2;j++) sum+=packet[j];
            packet[len+2]=-sum;
            struct xyauto_frame f={0};
            for(unsigned j=0;j<len+3;j++) assert(xyauto_feed(&f,packet[j])==ACC_NO_EVENT);
            assert(!f.used);
            tests++;
        }
        for(int p=0;p<4;p++) for(int len=3;len<=5;len++){
            struct xyauto_frame f={0};
            for(int j=0;j<len;j++) assert(xyauto_feed(&f,valid[p][j])==ACC_NO_EVENT);
            for(int j=0;j<6;j++) assert(xyauto_feed(&f,valid[k][j])==(j==5?expect[k]:ACC_NO_EVENT));
            tests++;
        }
    }
    printf("%u corruption, nested frame and recovery checks passed\n",tests);
}
