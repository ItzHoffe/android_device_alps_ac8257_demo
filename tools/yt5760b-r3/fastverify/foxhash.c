// Read-only SHA-256 for OrangeFox R2. Link against the recovery's BoringSSL.
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#ifdef __ANDROID__
typedef struct evp_md_ctx_st EVP_MD_CTX;
typedef struct evp_md_st EVP_MD;
extern EVP_MD_CTX *EVP_MD_CTX_new(void);
extern void EVP_MD_CTX_free(EVP_MD_CTX *);
extern const EVP_MD *EVP_sha256(void);
extern int EVP_DigestInit_ex(EVP_MD_CTX *,const EVP_MD *,void *);
extern int EVP_DigestUpdate(EVP_MD_CTX *, const void *, size_t);
extern int EVP_DigestFinal_ex(EVP_MD_CTX *,unsigned char *,unsigned int *);
#else
#include <openssl/evp.h>
#endif

#define RANGE (16U*1024U*1024U)
static unsigned char buf[262144];
int main(int argc,char **argv) {
    if (argc!=2 && argc!=3) return 2;
    int fd=open(argv[1],O_RDONLY|O_CLOEXEC);
    if (fd<0) return 3;
    if (argc==3) {
        char *end=NULL;
        long idx=strtol(argv[2],&end,10);
        if (!argv[2][0] || *end || idx<0 || idx>=192) return 4;
        off_t pos=(off_t)idx*RANGE;
        if (lseek(fd,pos,SEEK_SET)!=pos) return 5;
    }
    EVP_MD_CTX *ctx=EVP_MD_CTX_new();
    if (!ctx || EVP_DigestInit_ex(ctx,EVP_sha256(),NULL)!=1) return 6;
    size_t left=RANGE;
    while (argc==2 || left) {
        size_t want=argc==3 && left<sizeof(buf)?left:sizeof(buf);
        ssize_t got=read(fd,buf,want);
        if (got<0 && errno==EINTR) continue;
        if (got<0 || (!got && argc==3)) return 7;
        if (!got) break;
        if (EVP_DigestUpdate(ctx,buf,(size_t)got)!=1) return 8;
        if (argc==3) left-=(size_t)got;
    }
    unsigned char hash[64];
    unsigned int len=0;
    if (close(fd) || EVP_DigestFinal_ex(ctx,hash,&len)!=1 || len!=32) return 9;
    EVP_MD_CTX_free(ctx);
    for (unsigned i=0;i<len;i++) printf("%02x",hash[i]);
    return puts("")<0 || fflush(stdout)!=0;
}
