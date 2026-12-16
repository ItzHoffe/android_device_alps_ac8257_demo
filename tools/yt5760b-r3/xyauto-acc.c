#define _DEFAULT_SOURCE

#include "standby.h"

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


#include <sys/wait.h>
#include <signal.h>
#include <stdlib.h>

// Serial processing must never wait for the framework. Coalesce obsolete requests.
struct power_worker {
    pid_t pid;
    int64_t started;
    int pending;
    bool asleep_requested;
};

static void dispatch(struct power_worker *w, int64_t now)
{
    if (w->pid > 0) {
        int status = 0;
        pid_t done = waitpid(w->pid, &status, WNOHANG);
        if (!done) {
            if (now - w->started > 5000)
                kill(w->pid, SIGKILL);
            return;
        }
        if (done < 0 && errno == EINTR)
            return;
        if (done < 0 || !WIFEXITED(status) || WEXITSTATUS(status))
            fprintf(stderr, "yt5760b-acc: input command failed\n");
        w->pid = 0;
    }
    if (!w->pending)
        return;
    const char *action = w->pending == 223 ? "KEYCODE_SLEEP" : "KEYCODE_WAKEUP";
    w->pid = fork();
    if (!w->pid) {
        execl("/system/bin/input", "input", "keyevent", action, (char *)NULL);
        _exit(127);
    }
    if (w->pid < 0) {
        fprintf(stderr, "yt5760b-acc: fork failed\n");
        return;
    }
    w->started = now;
    w->pending = 0;
}

static struct power_worker worker;
static void wake_if_needed(void)
{
    if (worker.asleep_requested) {
        worker.asleep_requested = false;
        worker.pending = 224;
    }
}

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
    int fd = open("/dev/ttyS2", O_RDWR | O_NONBLOCK | O_NOCTTY | O_CLOEXEC);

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
    struct standby state = {0};

    for (;;) {
        int ready = poll(&input, 1, state.pending ? 20 : 500);
        if (ready < 0 && errno == EINTR)
            continue;
        if (ready < 0 || (input.revents & (POLLERR | POLLHUP | POLLNVAL)))
            break;

        int64_t now = clock_ms(CLOCK_MONOTONIC);
        int64_t resumed_offset = clock_ms(CLOCK_BOOTTIME) - now;
        if (resumed_offset > suspend_offset + 100) {
            wake_if_needed();
            state = (struct standby){0};
            frame.used = 0;
            /* A missed MCU ON frame must not strand the separate ACC gate. */
            if (!touch_on && !set_touch_gate(gpio, 1))
                break;
            touch_on = true;
            suspend_offset = resumed_offset;
        }
        dispatch(&worker, now);
        if (now - last_input > 100)
            frame.used = 0;
        // Drain queued ON events before authorizing a standby response.
        if (!ready) {
            if (due(&state, now) && !frame.used) {
                if (now - state.due > 500) {
                    state.pending = false;
                    continue;
                }
                ssize_t n = write(serial, standby_ack, sizeof(standby_ack));
                if (n < 0 && (errno == EAGAIN || errno == EINTR))
                    continue;
                if (n != (ssize_t)sizeof(standby_ack)) {
                    fprintf(stderr, "yt5760b-acc: incomplete standby TX %zd\n", n);
                    return;
                }
                worker.asleep_requested = true;
                worker.pending = 223;
                state.sent = true;
                state.pending = false;
                fprintf(stderr, "yt5760b-acc: standby acknowledged\n");
            }
            continue;
        }

        uint8_t bytes[128];
        ssize_t size = read(serial, bytes, sizeof(bytes));
        if (size < 0 && (errno == EAGAIN || errno == EINTR))
            continue;
        if (size <= 0)
            break;
        last_input = now;
        for (ssize_t i = 0; i < size; ++i) {
            enum acc_event event = xyauto_feed(&frame, bytes[i]);
            if (event == ACC_ON)
                wake_if_needed();
            observe(&state, event, now);
            if (event == STANDBY_REQUEST)
                continue;
            bool on = event == ACC_ON;
            if (event != ACC_NO_EVENT && on != touch_on) {
                if (!set_touch_gate(gpio, on))
                    return;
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
                wake_if_needed();
                dispatch(&worker, clock_ms(CLOCK_MONOTONIC));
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
