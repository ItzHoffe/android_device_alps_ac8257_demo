#pragma once
#include "xyauto-acc-frame.h"
#include <stdbool.h>

// NewkeypadMonitor.realDataSend: length includes the checksum, not the header.
static const uint8_t standby_ack[] = {0x5a,0xa5,3,5,0x15,0xe6};
struct standby {
    bool off, pending, sent;
    int64_t due;
};

static inline void observe(struct standby *s, enum acc_event e, int64_t now)
{
    if (e == ACC_ON) {
        *s = (struct standby){0};
    } else if (e == ACC_OFF) {
        s->off = true;
    } else if (e == STANDBY_REQUEST && s->off && !s->pending && !s->sent) {
        s->pending = true;
        s->due = now + 20;
    }
}

static inline bool due(const struct standby *s, int64_t now)
{
    return s->pending && s->off && !s->sent && now >= s->due;
}
