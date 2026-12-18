#include "standby.h"

#include <assert.h>
#include <stdio.h>

static enum acc_event feed(struct xyauto_frame *frame, const uint8_t *bytes, size_t count)
{
    enum acc_event found = ACC_NO_EVENT;

    for (size_t i = 0; i < count; ++i) {
        enum acc_event event = xyauto_feed(frame, bytes[i]);
        if (event != ACC_NO_EVENT) {
            assert(found == ACC_NO_EVENT);
            found = event;
        }
    }
    return found;
}

int main(void)
{
    struct xyauto_frame frame = { 0 };
    const uint8_t on[] = { 0x5a, 0xa5, 3, 0x12, 4, 0xea };
    const uint8_t off[] = { 0x5a, 0xa5, 3, 0x12, 3, 0xeb };
    const uint8_t noise[] = { 0x5a, 0x5a, 0xa5, 0xff, 0xac };
    const uint8_t bad_checksum[] = { 0x5a, 0xa5, 3, 0x12, 3, 0xea };
    const uint8_t lights[] = { 0x5a, 0xa5, 3, 0x12, 1, 0xed };
    const uint8_t nested[] = { 0x5a, 0xa5, 8, 0x31, 0x5a, 0xa5, 3, 0x12, 3, 0xeb, 0xcd };

    assert(feed(&frame, noise, sizeof(noise)) == ACC_NO_EVENT);
    assert(feed(&frame, on, 2) == ACC_NO_EVENT);
    assert(feed(&frame, on + 2, sizeof(on) - 2) == ACC_ON);
    assert(feed(&frame, bad_checksum, sizeof(bad_checksum)) == ACC_NO_EVENT);
    assert(feed(&frame, lights, sizeof(lights)) == ACC_NO_EVENT);
    assert(feed(&frame, nested, sizeof(nested)) == ACC_NO_EVENT);
    assert(frame.used == 0);
    assert(feed(&frame, off, sizeof(off)) == ACC_OFF);
    assert(feed(&frame, on, sizeof(on)) == ACC_ON);
    struct standby s = {0};
    uint8_t request[] = {0x5a,0xa5,3,5,16,0xeb};
    request[5] ^= 1;
    assert(feed(&frame, request, 6) == ACC_NO_EVENT);
    request[5] ^= 1;
    enum acc_event e = feed(&frame, request, 6);
    assert(e == STANDBY_REQUEST);
    observe(&s, e, 0);
    assert(!due(&s, 100));
    observe(&s, ACC_OFF, 100);
    assert(!due(&s, 150));
    observe(&s, e, 200);
    observe(&s, e, 215);
    assert(!due(&s, 219) && due(&s, 220));
    observe(&s, ACC_ON, 220);
    assert(!due(&s, 221));
    observe(&s, ACC_OFF, 230);
    observe(&s, e, 240);
    assert(due(&s, 260));
    s.sent = true;
    s.pending = false;
    observe(&s, e, 280);
    assert(!due(&s, 310));
    assert((uint8_t)(standby_ack[3]+standby_ack[4]+standby_ack[5]) == 0);
    assert(feed(&frame, standby_ack, 6) == ACC_NO_EVENT);
    puts("Standby checksum, duplicate suppression and rapid ON cancellation passed");
    puts("XYAuto ACC parser passed split frames, garbage, checksum, unrelated and nested frames");
    return 0;
}
