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
#ifdef __ANDROID__
#include <sys/system_properties.h>
#endif

static bool framework_ready(void)
{
#ifdef __ANDROID__
    // R3 diagnostic only. Never change enforcement or broaden the serial policy.
    char complete[PROP_VALUE_MAX] = {0}, mode = '?';
    if (__system_property_get("sys.boot_completed", complete) != 1 ||
        complete[0] != '1' || access("/system/bin/input", X_OK))
        return false;
    int fd = open("/sys/fs/selinux/enforce", O_RDONLY | O_CLOEXEC);
    if (fd < 0)
        return false;
    ssize_t n = read(fd, &mode, 1);
    close(fd);
    return n == 1 && mode == '0';
#else
    return getenv("MOCK_BLOCK") == NULL;
#endif
}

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
        close(STDERR_FILENO);
        execl("/system/bin/input", "input", "keyevent", action, (char *)NULL);
        _exit(127);
    }
    if (w->pid < 0) {
        fprintf(stderr, "yt5760b-acc: fork failed\n");
        return;
    }
    fprintf(stderr, "yt5760b-acc: launched %s pid=%d\n", action, w->pid);
    w->started = now;
    w->pending = 0;
}

static struct power_worker worker;
static void wake_if_needed(void)
{
    if (worker.asleep_requested) {
        worker.asleep_requested = false;
        // If the sleep process never started, simply cancel the queued job.
        worker.pending = worker.pending == 223 ? 0 : 224;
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

    if (fd < 0) {
        fprintf(stderr, "yt5760b-acc: serial read-only fallback\n");
        fd = open("/dev/ttyS2", O_RDONLY | O_NONBLOCK | O_NOCTTY | O_CLOEXEC);
    }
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

/* Stock NewkeypadMonitor.sendGPSReadytoMCU, including payload checksum.
 * Test only the silent start. Do not query identity or change audio/power. */
static const uint8_t gps_ready[] = {0x5a, 0xa5, 0x02, 0x64, 0x9c};
static bool startup_done; /* persists across tty reopen in this process */

/* Independent of serial ACK and input. Only contact the running receiver.
 * A slow system_server must never block the UART. Retry a missing receiver
 * only during the initial boot window, since it may register after OFF. */
static struct {
    pid_t pid;
    bool off, notified, checking, present;
    int64_t due, limit, started;
} app;

static void app_edge(bool off, int64_t now)
{
    if (app.off == off)
        return;
    app.off = off;
    app.present = false;
    app.due = now + (off ? 250 : 0);
    app.limit = now + (off ? 45000 : 10000);
    fprintf(stderr, "yt5760b-acc: MCU ACC %s\n", off ? "off" : "on");
}

static void app_poll(int64_t now)
{
    if (app.pid > 0) {
        int status = 0;
        pid_t done = waitpid(app.pid, &status, WNOHANG);
        if (!done) {
            if (now - app.started > 4000)
                kill(app.pid, SIGKILL);
            return;
        }
        if (done < 0 && errno == EINTR)
            return;
        app.pid = 0;
        if (app.checking) {
            app.checking = false;
            app.present = app.off && done > 0 && WIFEXITED(status) && !WEXITSTATUS(status);
            if (app.off)
                app.due = now + (app.present ? 0 : 5000);
        }
        fprintf(stderr, "yt5760b-acc: receiver worker status=%d\n", status);
    }
    if (app.off == app.notified || now < app.due || now > app.limit)
        return;
    app.due = now + 1000;
    if (!framework_ready() || access("/system/bin/cmd", X_OK))
        return;
    app.checking = app.off && !app.present;
    app.pid = fork();
    if (!app.pid) {
        close(STDERR_FILENO);
        const char *action = app.off ? "xy.android.acc.off" : "xy.android.acc.on";
        if (app.checking) {
            /* No user-controlled data in the command. Do not retain dumps. */
            execl("/system/bin/sh", "sh", "-c",
                  "dumpsys activity broadcasts | grep -A 2 '^ *xy[.]android[.]acc[.]off:' | grep -q 'org[.]librehu[.]headunit/'",
                  (char *)NULL);
        } else {
            execl("/system/bin/cmd", "cmd", "activity", "broadcast", "--user", "0",
                  "--receiver-registered-only", "--receiver-foreground",
                  "-p", "org.librehu.headunit", "-a", action, (char *)NULL);
        }
        _exit(127);
    }
    if (app.pid > 0) {
        app.started = now;
        if (app.checking)
            return;
        app.notified = app.off;
        fprintf(stderr, "yt5760b-acc: notify headunit %s\n", app.off ? "off" : "on");
    }
}

static void monitor_acc(int serial, int gpio)
{
    struct pollfd input = { .fd = serial, .events = POLLIN };
    struct xyauto_frame frame = { 0 };
    int64_t suspend_offset = clock_ms(CLOCK_BOOTTIME) - clock_ms(CLOCK_MONOTONIC);
    int64_t last_input = clock_ms(CLOCK_MONOTONIC);
    const int64_t startup_at = last_input + 2000;
    bool touch_on = true;
    struct standby state = {0};
    int flags = fcntl(serial, F_GETFL);
    bool writable = flags >= 0 && (flags & O_ACCMODE) == O_RDWR;
    int64_t sleep_at = 0;

    for (;;) {
        // Count from the request, not the most recent unrelated MCU byte.
        // Expired timers still poll with timeout zero, so a queued ON wins.
        int timeout = worker.pid > 0 || worker.pending ? 20 : 500;
        if (app.pid > 0 && timeout > 100)
            timeout = 100;
        if (state.pending || worker.pending == 223) {
            int64_t deadline = state.pending ? state.due : sleep_at;
            if (frame.used)
                deadline = last_input + 101;
            int64_t left = deadline - clock_ms(CLOCK_MONOTONIC);
            timeout = left <= 0 ? 0 : (left > 100 ? 100 : (int)left);
        }
        int ready = poll(&input, 1, timeout);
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
            /* Suppress delayed OFF after resume. Only real ON notifies the app. */
            if (app.off)
                app.limit = 0;
            fprintf(stderr, "yt5760b-acc: kernel resumed, waiting for MCU ON\n");
        }
        // Never start sleep before handling buffered UART events.
        if (worker.pending != 223)
            dispatch(&worker, now);
        if (now - last_input > 100)
            frame.used = 0;
        // Drain queued ON events before authorizing a standby response.
        if (!ready) {
            if (!state.pending && worker.pending != 223)
                app_poll(now);
            if (!startup_done && writable && now >= startup_at &&
                !frame.used && !state.off && !state.pending && !worker.pending &&
                !worker.pid && framework_ready()) {
                /* No retries on a short write. Never replay a partial frame. */
                startup_done = true;
                ssize_t sent = write(serial, gps_ready, sizeof(gps_ready));
                fprintf(stderr, "yt5760b-acc: GPS ready TX %zd/5\n", sent);
            }
            if (worker.pending == 223 && now >= sleep_at && !frame.used) {
                if (!state.off || now - sleep_at > 500 || !framework_ready()) {
                    wake_if_needed();
                } else {
                    dispatch(&worker, now);
                    if (worker.pending == 223)
                        wake_if_needed(); // fork failed, never spin or send a stale sleep
                }
            }
            if (due(&state, now) && !frame.used) {
                if (!writable || !framework_ready() || worker.pid > 0 || worker.pending) {
                    fprintf(stderr, "yt5760b-acc: standby deferred, adapter not ready\n");
                    state.pending = false;
                    continue;
                }
                if (now - state.due > 500) {
                    state.pending = false;
                    continue;
                }
                ssize_t n = write(serial, standby_ack, sizeof(standby_ack));
                if (n < 0 && (errno == EAGAIN || errno == EINTR)) {
                    // Retry for at most 500 ms without spinning on a full TX queue.
                    if (now - state.due < 495)
                        poll(NULL, 0, 5);
                    else
                        state.pending = false;
                    continue;
                }
                if (n != (ssize_t)sizeof(standby_ack)) {
                    fprintf(stderr, "yt5760b-acc: incomplete standby TX %zd\n", n);
                    return;
                }
                worker.asleep_requested = true;
                // Allow TX to progress and a fast ON to cancel before Android sleeps.
                sleep_at = now + 40;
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
        if (!startup_done)
            fprintf(stderr, "yt5760b-acc: unsolicited MCU RX, skip GPS ready\n");
        startup_done = true;
        last_input = now;
        for (ssize_t i = 0; i < size; ++i) {
            enum acc_event event = xyauto_feed(&frame, bytes[i]);
            if (writable && (event == ACC_ON || event == ACC_OFF))
                app_edge(event == ACC_OFF, now);
            if (event == ACC_ON)
                wake_if_needed();
            if (event == STANDBY_REQUEST)
                fprintf(stderr, "yt5760b-acc: standby request off=%d\n", state.off);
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
        if (!frame.used && !state.pending && worker.pending != 223)
            app_poll(now);
    }
}

int main(void)
{
#if defined(__ANDROID__) && !defined(ACC_HOST_TEST)
    int logfd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC | O_NONBLOCK);
    if (logfd >= 0 && logfd != STDERR_FILENO) {
        dup2(logfd, STDERR_FILENO);
        close(logfd);
    }
#endif
    for (;;) {
        dispatch(&worker, clock_ms(CLOCK_MONOTONIC));
        if (app.pid > 0 && !app.off)
            app_poll(clock_ms(CLOCK_MONOTONIC));
        int gpio = open("/dev/mygpio", O_RDONLY | O_CLOEXEC);
        if (gpio < 0) {
            sleep(2);
            continue;
        }
        if (set_touch_gate(gpio, 1)) {
            int serial = open_mcu();
            if (serial >= 0) {
                monitor_acc(serial, gpio);
                /* A lost port invalidates any queued OFF command. */
                if (app.off)
                    app.limit = 0;
                wake_if_needed();
                dispatch(&worker, clock_ms(CLOCK_MONOTONIC));
        if (app.pid > 0 && !app.off)
            app_poll(clock_ms(CLOCK_MONOTONIC));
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
