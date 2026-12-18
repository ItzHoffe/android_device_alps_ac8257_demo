#include <dlfcn.h>
#include <errno.h>
#include <pthread.h>

struct sync_fence_info_data;
struct sync_pt_info;

static pthread_once_t resolve_once = PTHREAD_ONCE_INIT;
static int (*legacy_wait)(int, int);
static struct sync_fence_info_data *(*legacy_info)(int);
static void (*legacy_free)(struct sync_fence_info_data *);
static struct sync_pt_info *(*legacy_iter)(struct sync_fence_info_data *, struct sync_pt_info *);

static void resolve_legacy_sync(void)
{
    void *handle = dlopen("libs9nc.so", RTLD_NOW | RTLD_LOCAL);

    if (handle == NULL)
        return;

    legacy_wait = dlsym(handle, "sync_wait");
    legacy_info = dlsym(handle, "sync_fence_info");
    legacy_free = dlsym(handle, "sync_fence_info_free");
    legacy_iter = dlsym(handle, "sync_pt_info");
}

int sync_wait(int fd, int timeout)
{
    pthread_once(&resolve_once, resolve_legacy_sync);
    if (legacy_wait != NULL)
        return legacy_wait(fd, timeout);
    errno = ENOSYS;
    return -1;
}

struct sync_fence_info_data *sync_fence_info(int fd)
{
    pthread_once(&resolve_once, resolve_legacy_sync);
    if (legacy_info != NULL && legacy_free != NULL && legacy_iter != NULL)
        return legacy_info(fd);
    errno = ENOSYS;
    return NULL;
}

void sync_fence_info_free(struct sync_fence_info_data *info)
{
    pthread_once(&resolve_once, resolve_legacy_sync);
    if (legacy_free != NULL)
        legacy_free(info);
}

struct sync_pt_info *sync_pt_info(struct sync_fence_info_data *info, struct sync_pt_info *previous)
{
    pthread_once(&resolve_once, resolve_legacy_sync);
    if (legacy_iter != NULL)
        return legacy_iter(info, previous);
    errno = ENOSYS;
    return NULL;
}
