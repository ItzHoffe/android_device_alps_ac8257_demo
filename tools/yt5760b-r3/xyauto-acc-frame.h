#ifndef YT5760B_XYAUTO_ACC_FRAME_H
#define YT5760B_XYAUTO_ACC_FRAME_H

#include <stddef.h>
#include <stdint.h>

enum acc_event { ACC_NO_EVENT, ACC_OFF, ACC_ON, STANDBY_REQUEST };

struct xyauto_frame {
    uint8_t bytes[204];
    size_t used;
};

static enum acc_event xyauto_feed(struct xyauto_frame *frame, uint8_t byte)
{
    uint8_t sum = 0;
    size_t i;

    switch (frame->used) {
    case 0:
        if (byte == 0x5a)
            frame->bytes[frame->used++] = byte;
        return ACC_NO_EVENT;
    case 1:
        if (byte != 0xa5) {
            frame->used = byte == 0x5a;
            return ACC_NO_EVENT;
        }
        break;
    case 2:
        if (byte < 2 || byte > sizeof(frame->bytes) - 3) {
            frame->used = byte == 0x5a;
            return ACC_NO_EVENT;
        }
        break;
    }

    frame->bytes[frame->used++] = byte;
    if (frame->used < 3 || frame->used < 3u + frame->bytes[2])
        return ACC_NO_EVENT;

    for (i = 3; i < frame->used; ++i)
        sum += frame->bytes[i];
    frame->used = sum && byte == 0x5a;
    if (sum || frame->bytes[2] != 3)
        return ACC_NO_EVENT;
    if (frame->bytes[3] == 5 && frame->bytes[4] == 0x10)
        return STANDBY_REQUEST;
    if (frame->bytes[3] != 0x12)
        return ACC_NO_EVENT;
    if (frame->bytes[4] == 3)
        return ACC_OFF;
    if (frame->bytes[4] == 4)
        return ACC_ON;
    return ACC_NO_EVENT;
}

#endif
