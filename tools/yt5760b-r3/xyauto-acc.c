#define _DEFAULT_SOURCE

#include "xyauto-acc-frame.h"

#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

#define XY_ACC_STATE _IOWR('U', 0x82, int)
_Static_assert(XY_ACC_STATE == 0xc0045582u, "Unexpected XYAuto ACC ioctl");

static int64_t clock_ms(clockid_t clock)
{
    struct timespec time;

    if (clock_gettime(clock, &time) != 0)
        return -1;
    return (int64_t)time.tv_sec * 1000 + time.tv_nsec / 1000000;
}

static int open_mcu(void)
{
    struct termios options;
    int fd = open("/dev/ttyS2", O_RDONLY | O_NONBLOCK | O_NOCTTY | O_CLOEXEC);

    if (fd < 0)
        return -1;
    if (tcgetattr(fd, &options) == 0) {
        cfmakeraw(&options);
        options.c_cflag &= ~(CRTSCTS | CSTOPB | PARENB | CSIZE);
        options.c_cflag |= CS8 | CLOCAL | CREAD;
        if (cfsetispeed(&options, B115200) == 0 &&
            cfsetospeed(&options, B115200) == 0 &&
            tcsetattr(fd, TCSANOW, &options) == 0)
            return fd;
    }
    int error = errno;
    close(fd);
    errno = error;
    return -1;
}

static void led_sample(const char *event)
{
    int fd = open("/sys/class/leds/button-backlight/brightness", O_RDONLY | O_CLOEXEC);
    char value[24];
    ssize_t n = fd < 0 ? -1 : read(fd, value, sizeof(value)-1);
    if (fd >= 0)
        close(fd);
    if (n > 0)
        value[n] = 0;
    fprintf(stderr, "yt5760b-led: boot_ms=%lld %s requested=%s\n",
            (long long)clock_ms(CLOCK_BOOTTIME), event, n > 0 ? value : "unknown");
}

static bool set_touch_gate(int fd, int state)
{
    if (ioctl(fd, XY_ACC_STATE, &state) < 0) {
        fprintf(stderr, "yt5760b-acc: touch gate: %s\n", strerror(errno));
        return false;
    }
    fprintf(stderr, "yt5760b-acc: touch gate %s\n", state ? "open" : "closed");
    return true;
}

static void monitor_acc(int serial, int gpio)
{
    struct pollfd input = { .fd = serial, .events = POLLIN };
    struct xyauto_frame frame = { 0 };
    int64_t suspend_offset = clock_ms(CLOCK_BOOTTIME) - clock_ms(CLOCK_MONOTONIC);
    int64_t last_input = clock_ms(CLOCK_MONOTONIC);
    bool touch_on = true;
    int64_t sample_at = -1;

    for (;;) {
        int ready = poll(&input, 1, 500);
        if (ready < 0 && errno == EINTR)
            continue;
        if (ready < 0 || (input.revents & (POLLERR | POLLHUP | POLLNVAL)))
            break;

        int64_t now = clock_ms(CLOCK_MONOTONIC);
        int64_t resumed_offset = clock_ms(CLOCK_BOOTTIME) - now;
        if (resumed_offset > suspend_offset + 100) {
            led_sample("resume");
            sample_at = -1;
            frame.used = 0;
            /* A missed MCU ON frame must not strand the separate ACC gate. */
            if (!touch_on && !set_touch_gate(gpio, 1))
                break;
            touch_on = true;
            suspend_offset = resumed_offset;
        }
        if (now - last_input > 100)
            frame.used = 0;
        if (sample_at >= 0 && now >= sample_at) {
            led_sample("off+5s");
            sample_at = -1;
        }
        if (!ready)
            continue;

        uint8_t bytes[128];
        ssize_t size = read(serial, bytes, sizeof(bytes));
        if (size < 0 && (errno == EAGAIN || errno == EINTR))
            continue;
        if (size <= 0)
            break;
        last_input = now;
        for (ssize_t i = 0; i < size; ++i) {
            enum acc_event event = xyauto_feed(&frame, bytes[i]);
            bool on = event == ACC_ON;
            if (event != ACC_NO_EVENT && on != touch_on) {
                if (!set_touch_gate(gpio, on))
                    return;
                led_sample(on ? "on" : "off");
                sample_at = on ? -1 : now + 5000;
                touch_on = on;
            }
        }
    }
}

int main(void)
{
    for (;;) {
        int gpio = open("/dev/mygpio", O_RDONLY | O_CLOEXEC);
        if (gpio < 0) {
            sleep(2);
            continue;
        }
        if (set_touch_gate(gpio, 1)) {
            int serial = open_mcu();
            if (serial >= 0) {
                monitor_acc(serial, gpio);
                close(serial);
                set_touch_gate(gpio, 1);
            } else {
                fprintf(stderr, "yt5760b-acc: MCU serial: %s\n", strerror(errno));
            }
        }
        close(gpio);
        sleep(2);
    }
}
