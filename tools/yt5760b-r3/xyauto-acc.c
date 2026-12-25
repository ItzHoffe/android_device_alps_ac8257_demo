#define _DEFAULT_SOURCE

#include "standby.h"

#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>


#include <sys/wait.h>
#include <signal.h>
#include <stdlib.h>
#ifdef __ANDROID__
#include <sys/system_properties.h>
#endif

// Use the existing logd policy. Never redirect worker stderr into kernel logs.
#if defined(__ANDROID__) && !defined(ACC_HOST_TEST)
#include <android/log.h>
#define ACC_LOG(...) do { \
    int acc_saved_errno = errno; \
    (void)__android_log_print(ANDROID_LOG_INFO, "yt5760b-acc", __VA_ARGS__); \
    errno = acc_saved_errno; \
} while (0)
#else
#define ACC_LOG(...) fprintf(stderr, __VA_ARGS__)
#endif

/* Only call in forked JVM children. Never change the daemon environment. */
static void acc_java_env(void)
{
    if (setenv("LD_LIBRARY_PATH", "/system/lib64/yt5760b_acc", 1))
        _exit(127);
}

static bool framework_ready(void)
{
#ifdef __ANDROID__
    // R26 uses named device permissions in enforcing mode. Readiness is an
    // Android lifecycle check and must not depend on disabling SELinux.
    char complete[PROP_VALUE_MAX] = {0};
    return __system_property_get("sys.boot_completed", complete) == 1 &&
           complete[0] == '1' && access("/system/bin/input", X_OK) == 0;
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
            ACC_LOG("yt5760b-acc: input command failed\n");
        w->pid = 0;
    }
    if (!w->pending)
        return;
    const char *action = w->pending == 223 ? "KEYCODE_SLEEP" : "KEYCODE_WAKEUP";
    w->pid = fork();
    if (!w->pid) {
        close(STDERR_FILENO);
        acc_java_env();
        execl("/system/bin/input", "input", "keyevent", action, (char *)NULL);
        _exit(127);
    }
    if (w->pid < 0) {
        ACC_LOG("yt5760b-acc: fork failed\n");
        return;
    }
    ACC_LOG("yt5760b-acc: launched %s pid=%d\n", action, w->pid);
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
        ACC_LOG("yt5760b-acc: serial read-only fallback\n");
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
        ACC_LOG("yt5760b-acc: touch gate: %s\n", strerror(errno));
        return false;
    }
    ACC_LOG("yt5760b-acc: touch gate %s\n", state ? "open" : "closed");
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
    unsigned attempts;
    int64_t due, limit, started;
} app;

static void app_edge(bool off, int64_t now)
{
    if (app.off == off)
        return;
    app.off = off;
    app.attempts = 0;
    app.present = false;
    app.due = now + (off ? 250 : 0);
    app.limit = now + (off ? 45000 : 10000);
    ACC_LOG("yt5760b-acc: MCU ACC %s\n", off ? "off" : "on");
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
        } else if (done > 0 && WIFEXITED(status) && WEXITSTATUS(status) &&
                   app.notified == app.off && app.attempts && app.attempts < 3) {
            /* A fork is not a successful broadcast. Retry explicit command
             * errors only while this edge is current. Do not replay ambiguous
             * timeouts or send stale OFF after wake. Keep the existing limit. */
            app.notified = !app.off;
            app.due = now + 500;
        }
        ACC_LOG("yt5760b-acc: receiver worker status=%d\n", status);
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
        app.attempts++;
        app.notified = app.off;
        ACC_LOG("yt5760b-acc: notify headunit %s\n", app.off ? "off" : "on");
    }
}

/* ACC GPS worker. The socket is a lease. Closing it cancels a late
 * helper or resumes the session it paused, including on adapter exit. */
static struct {
    pid_t pid;
    int fd;
    bool off, granted;
    unsigned attempts;
    int64_t due, deadline;
} gps = {.fd = -1};

static void gps_release(void)
{
    if (gps.fd >= 0) {
        /* Before the permit the child cannot have stopped navigation.
         * After the permit only close the lease so it can restore GPS. */
        if (!gps.granted && gps.pid > 0)
            kill(gps.pid, SIGKILL);
        close(gps.fd);
    }
    gps.fd = -1;
    gps.off = false;
    gps.granted = false;
    gps.attempts = 0;
}

static void gps_edge(bool off, int64_t now)
{
    if (!off)
        gps_release();
    else if (!gps.off) {
        gps.off = true;
        gps.due = now + 350;
    }
}

static void gps_poll(int64_t now)
{
    if (gps.pid > 0) {
        int status = 0;
        pid_t done = waitpid(gps.pid, &status, WNOHANG);
        if (!done) {
            if (gps.fd >= 0 && !gps.granted) {
                char c;
                if (now > gps.deadline) {
                    kill(gps.pid, SIGKILL);
                    close(gps.fd);
                    gps.fd = -1;
                } else if (recv(gps.fd,&c,1,MSG_DONTWAIT)==1 && c=='R') {
                    gps.granted = send(gps.fd,"A",1,MSG_NOSIGNAL)==1;
                }
            }
            return;
        }
        if (done<0 && errno==EINTR)
            return;
        ACC_LOG("yt5760b-acc: GPS worker status=%d\n",status);
        gps.pid = 0;
        if (gps.fd >= 0)
            close(gps.fd);
        gps.fd = -1;
        gps.granted = false;
    }
    if (!gps.off || gps.attempts >= 2 || now < gps.due || !framework_ready())
        return;
    gps.attempts++;
    gps.due = now + 8000;
    int pair[2];
    if (socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0,pair))
        return;
    gps.pid = fork();
    if (!gps.pid) {
        close(pair[0]);
        if (dup2(pair[1],0)<0 || dup2(pair[1],1)<0)
            _exit(126);
        close(pair[1]);
        if (setenv("CLASSPATH","/system/framework/yt5760b-accgps.jar",1))
            _exit(126);
        acc_java_env();
        execl("/system/bin/app_process","app_process","/system/bin","AccGps","acc",(char *)NULL);
        _exit(127);
    }
    close(pair[1]);
    if (gps.pid < 0) {
        close(pair[0]);
        return;
    }
    gps.fd = pair[0];
    gps.deadline = now + 6000;
}

/* Stock mxypressedEventObserver sends 54 before re-running boot init.
 * Device state 0d is a separate request, never infer it from state 04.
 * Only operate on this unit's verified PMIC wake following our standby ACK. */
#include <linux/input.h>
struct wake_exchange {
    int64_t start, due, reply, sample;
    unsigned stage, samples, bytes;
    bool answered;
};

enum { WAIT_REASON = 4 };
/* The kernel emits one complete line per leaf IRQ, in any position. */
// SPM alone is a controller report, not evidence that ACC turned on.
// Keep mixed/unknown records on the existing fail-open path.
enum { BACKGROUND_WAKE = 2 };
static int pmic_resume(void)
{
    char reason[4097];
    int fd = open("/sys/kernel/wakeup_reasons/last_resume_reason", O_RDONLY|O_CLOEXEC);
    if (fd < 0) return -1;
    ssize_t n = read(fd, reason, sizeof(reason)-1);
    close(fd);
    if (n <= 0) return -1;
    if (n == (ssize_t)sizeof(reason)-1 || reason[n-1] != '\n' || memchr(reason,0,n)) return -1;
    reason[n] = 0;
    bool background = true;
    for (char *line = reason, *end; (end = strchr(line, '\n')); line = end + 1) {
        *end = 0;
        if (!strcmp(line, "164 pmic-eint")) return 1;
        if (strcmp(line, "18 SPM") && strcmp(line, "199 CCIF_AP_DATA") &&
            strcmp(line, "208 CCIF0_AP")) background = false;
    }
    return background ? BACKGROUND_WAKE : 0;
}

static int power_down(const char *path)
{
    unsigned char keys[KEY_MAX/8+1] = {0};
    int fd = open(path, O_RDONLY|O_CLOEXEC|O_NONBLOCK);
    if (fd < 0) return -1;
    int rc = ioctl(fd, EVIOCGKEY(sizeof(keys)), keys);
    close(fd);
    return rc < 0 ? -1 : !!(keys[KEY_POWER/8] & (1u << (KEY_POWER%8)));
}

/* Reading the kernel reason does not transmit to the MCU. A slow
 * incoming packet must not consume the 500 ms reason window. */
static void check_wake_reason(struct wake_exchange *w, int64_t now)
{
    if (now < w->due) return;
    w->due = now + 20;
    /* Only retry an empty/unreadable record. Never send on a timeout. */
    int reason = now-w->start > 500 ? 0 : pmic_resume();
    if (reason < 0) return;
    if (reason != 1 || !framework_ready()) {
        ACC_LOG("yt5760b-acc: no confirmed PMIC wake, skip MCU TX\n");
        w->stage = 0;
        return;
    }
    w->stage = 1;
    w->due = now + 20;
    ACC_LOG("yt5760b-acc: PMIC standby wake armed +%lld ms\n",
            (long long)(now-w->start));
}

static void wake_poll(struct wake_exchange *w, int fd, int64_t now)
{
    static const uint8_t launcher[] = {0x5a,0xa5,2,0x54,0xac};
    static const uint8_t answer[] = {0x5a,0xa5,3,5,0x17,0xe4};
    if (!w->stage) return;
    if (now-w->start > 10000) {
        w->stage = 0;
        return;
    }
    if (w->samples < 6 && now >= w->sample) {
        ACC_LOG("yt5760b-acc: wake +%lld ms KEY_POWER event0=%d event1=%d rx=%u\n",
            (long long)(now-w->start),power_down("/dev/input/event0"),
            power_down("/dev/input/event1"),w->bytes);
        w->sample = now + (w->samples++ < 2 ? 400 : 2200);
    }
    if (now < w->due && (!w->reply || now < w->reply)) return;
    const uint8_t *frame;
    size_t len;
    if (w->reply && now >= w->reply) {
        frame = answer; len = sizeof(answer);
        w->reply = 0;
        w->answered = true;
        if (w->due < now + 20) w->due = now + 20;
    } else if (w->stage == 1) {
        frame = launcher; len = sizeof(launcher);
        w->stage = 2; w->due = now + 500;
    } else if (w->stage == 2) {
        frame = gps_ready; len = sizeof(gps_ready);
        w->stage = 3; w->due = now + 20;
    } else return;
    ssize_t n = write(fd,frame,len);
    ACC_LOG("yt5760b-acc: wake TX %02x %zd/%zu\n",frame[3],n,len);
    if (n != (ssize_t)len) w->stage = 0;
}

/* R23: bounded post-standby checks. No wake lock, direct UART access or
 * synchronous Android command on the serial thread. Child owns a process
 * group so an ON edge also cancels a dumpsys/cmd subprocess. */
static struct {
    pid_t pid;
    int64_t due, deadline;
    unsigned attempt;
    bool delivered, cancelled;
} quiet;

static void quiet_cancel(void)
{
    quiet.due = 0;
    quiet.cancelled = true;
    if (quiet.pid > 0) {
        if (kill(-quiet.pid, SIGKILL) < 0)
            kill(quiet.pid, SIGKILL);
    }
}

#include "projection.h"

static void quiet_poll(int64_t now, bool allowed)
{
    if (quiet.pid > 0) {
        int status = 0;
        pid_t p = waitpid(quiet.pid, &status, WNOHANG);
        if (!p || (p < 0 && errno == EINTR)) {
            if (now > quiet.deadline || !allowed) {
                if (kill(-quiet.pid, SIGKILL) < 0)
                    kill(quiet.pid, SIGKILL);
            }
            return;
        }
        int result = allowed && !quiet.cancelled && p == quiet.pid && WIFEXITED(status)
                   ? WEXITSTATUS(status) : -1;
        if ((result == 24 || result == 25) && !session.waking && session.stops < 2 && !session.pid) {
            session.stops++;
            session_launch(false,now);
        }
        if (result == 23 || result == 25) {
            quiet.delivered = true;
            status = 0;
            ACC_LOG("yt5760b-acc: R23 late OFF delivered, suppress replay\n");
        }
        quiet.pid = 0;
        ACC_LOG("yt5760b-acc: R23 sleep check status=%d\n", status);
    }
    if (!allowed || !quiet.due || now < quiet.due || !framework_ready())
        return;
    /* No further work if the CPU slept and the deadline went stale. */
    if (now > quiet.due + 2000) {
        quiet.due = 0;
        return;
    }
    unsigned attempt = ++quiet.attempt;
    quiet.due = attempt == 1 ? now+8000 : attempt == 2 ? now+10000 : attempt == 3 ? now+14000 : 0;
    quiet.deadline = now + 6000;
    quiet.cancelled = false;
    quiet.pid = fork();
    if (!quiet.pid) {
        if (setpgid(0,0) || setenv("CLASSPATH","/system/framework/yt5760b-quiet.jar",1))
            _exit(126);
        acc_java_env();
        execl("/system/bin/app_process64","app_process64","/system/bin","R23Quiet",
              quiet.delivered ? "bt-only" : (attempt == 1 ? "first" : "retry"),
              attempt >= 2 ? "audio-check" : (char *)NULL, (char *)NULL);
        _exit(127);
    }
    if (quiet.pid > 0)
        setpgid(quiet.pid,quiet.pid);
}

#include "light.h"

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
    struct wake_exchange wake = {0};
    int64_t background_at = 0;
    int64_t sleep_at = 0;
    bool drain = false;
    struct keylight key = {0};
    keylight_schedule(&key, last_input);

    for (;;) {
        // Count from the request, not the most recent unrelated MCU byte.
        // Expired timers still poll with timeout zero, so a queued ON wins.
        int timeout = worker.pid > 0 || worker.pending ? 20 : 500;
        if ((app.pid > 0 || (gps.pid > 0 && !gps.granted)) && timeout > 100)
            timeout = 100;
        if (state.pending || worker.pending == 223) {
            int64_t deadline = state.pending ? state.due : sleep_at;
            if (frame.used)
                deadline = last_input + 101;
            int64_t left = deadline - clock_ms(CLOCK_MONOTONIC);
            timeout = left <= 0 ? 0 : (left > 100 ? 100 : (int)left);
        }
        if (session.pid > 0 && timeout > 100) timeout = 100;
        if ((background_at || wake.stage) && timeout > 20) timeout = 20;
        /* After a complete batch, poll once without waiting. Drain any queued
         * cancellation first, then run due work without needing a silent UART.
         * A partial packet still gets its normal interbyte timeout. */
        if (drain) timeout = 0;
        int ready = poll(&input, 1, timeout);
        if (ready < 0 && errno == EINTR)
            continue;
        if (ready < 0 || (input.revents & (POLLERR | POLLHUP | POLLNVAL)))
            break;

        int64_t now = clock_ms(CLOCK_MONOTONIC);
        bridge_poll(now);
        if (!ready) lamp_poll(now, state.off);
        int64_t resumed_offset = clock_ms(CLOCK_BOOTTIME) - now;
        bool resumed = resumed_offset > suspend_offset + 100;
        if (resumed) {
            suspend_offset = resumed_offset;
            frame.used = 0;
            background_at = 0;
        }
        // Never block the serial loop. Recheck a controller-only wake for
        // a delayed PMIC leaf. A validated ON frame wins at any time.
        if ((resumed || background_at) && state.sent && state.off &&
            worker.asleep_requested && pmic_resume() == BACKGROUND_WAKE) {
            if (!background_at) background_at = now + 500;
            if (now >= background_at) {
                background_at = 0;
                ACC_LOG("yt5760b-acc: R52 SPM/CCIF only, retaining standby\n");
            }
        } else if (resumed || background_at) {
            background_at = 0;
            bridge_cancel();
            quiet_cancel();
            session_cancel();
            wake = (struct wake_exchange){0};
            if (state.sent && state.off && writable && framework_ready())
                wake = (struct wake_exchange){.stage=WAIT_REASON,.start=now};
            gps_release();
            wake_if_needed();
            state = (struct standby){0};
            /* A missed MCU ON frame must not strand the separate ACC gate. */
            if (!touch_on && !set_touch_gate(gpio, 1))
                break;
            touch_on = true;
            keylight_schedule(&key, now);
            /* Suppress delayed OFF after resume. Only real ON notifies the app. */
            if (app.off)
                app.limit = 0;
            ACC_LOG("yt5760b-acc: kernel resumed, waiting for MCU ON\n");
        }
        if (wake.stage == WAIT_REASON) {
            check_wake_reason(&wake, now);
            if (wake.stage == 1) session_on(now);
        }
        // Never start sleep before handling buffered UART events.
        if (worker.pending != 223)
            dispatch(&worker, now);
        if (now - last_input > 100)
            frame.used = 0;
        // Drain queued ON events before authorizing a standby response.
        if (!ready) {
            drain = false;
            session_poll(now);
            quiet_poll(now, state.off && state.sent && worker.asleep_requested);
            if (wake.stage && wake.stage != WAIT_REASON && !frame.used && !state.pending)
                wake_poll(&wake, serial, now);
            if (!state.pending && worker.pending != 223)
                app_poll(now);
            if (!state.pending && worker.pending != 223)
                gps_poll(now);
            if (!startup_done && writable && now >= startup_at &&
                !frame.used && !state.off && !state.pending && !worker.pending &&
                !worker.pid && framework_ready()) {
                /* No retries on a short write. Never replay a partial frame. */
                startup_done = true;
                ssize_t sent = write(serial, gps_ready, sizeof(gps_ready));
                ACC_LOG("yt5760b-acc: GPS ready TX %zd/5\n", sent);
            }
            if (worker.pending == 223 && now >= sleep_at && !frame.used) {
                if (!state.off || now - sleep_at > 500 || !framework_ready()) {
                    bridge_cancel();
                    gps_release();
                    wake_if_needed();
                } else {
                    if (bridge.fd >= 0) {
                        sleep_at = now + 20;
                        continue;
                    }
                    dispatch(&worker, now);
                    if (worker.pending == 223) {
                        bridge_cancel();
                        gps_release();
                        wake_if_needed(); // fork failed
                    }
                }
            }
            if (due(&state, now) && !frame.used) {
                if (!writable || !framework_ready() || worker.pid > 0 || worker.pending) {
                    ACC_LOG("yt5760b-acc: standby deferred, adapter not ready\n");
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
                    ACC_LOG("yt5760b-acc: incomplete standby TX %zd\n", n);
                    goto cleanup;
                }
                // On an OFF boot, framework readiness can precede standby by
                // tens of seconds. Start the lease clock only after a full ACK.
                gps_edge(true, now);
                worker.asleep_requested = true;
                quiet.delivered = false;
                quiet.attempt = 0;
                quiet.due = now + 2000;
                // Allow TX to progress and a fast ON to cancel before Android sleeps.
                bridge_start(now);
                sleep_at = now + 40;
                worker.pending = 223;
                state.sent = true;
                key.lit = false; /* Standby invalidates the last active LED request. */
                state.pending = false;
                ACC_LOG("yt5760b-acc: standby acknowledged\n");
            }
            keylight_poll(&key, serial, now,
                !frame.used && !state.pending && !state.sent && !wake.stage &&
                !worker.pending && !worker.pid && now - last_input >= 100,
                state.off, writable);
            continue;
        }

        uint8_t bytes[128];
        ssize_t size = read(serial, bytes, sizeof(bytes));
        if (size < 0 && (errno == EAGAIN || errno == EINTR))
            continue;
        if (size <= 0)
            break;
        if (wake.stage && wake.bytes < 32)
            ACC_LOG("yt5760b-acc: wake RX count=%zd first=%02x\n",size,bytes[0]);
        if (wake.stage) wake.bytes += size;
        if (!startup_done)
            ACC_LOG("yt5760b-acc: unsolicited MCU RX, skip GPS ready\n");
        startup_done = true;
        last_input = now;
        for (ssize_t i = 0; i < size; ++i) {
            enum acc_event event = xyauto_feed(&frame, bytes[i]);
            if (event == LAMP_ON || event == LAMP_OFF) {
                if (!state.off && lamp.wanted != (event == LAMP_ON))
                    keylight_schedule(&key, now);
                lamp_edge(event == LAMP_ON, now);
                continue;
            }
            if (event == ACC_ON && (state.off || !key.lit))
                keylight_schedule(&key, now);
            if (event == ACC_OFF) {
                keylight_cancel(&key);
                background_at = 0;
                wake.stage = 0;
                if (!state.off) session_off();
            }
            if (event == ACC_QUERY) {
                if (wake.stage && !wake.answered && !wake.reply && now-wake.start < 9900)
                    wake.reply = now + 20;
                continue;
            }
            if (writable && (event == ACC_ON || event == ACC_OFF)) {
                if (event == ACC_ON) gps_release();
                app_edge(event == ACC_OFF, now);
            }
            if (event == ACC_ON) {
                background_at = 0;
                bridge_cancel();
                quiet_cancel();
                session_on(now);
                wake_if_needed();
            }
            if (event == STANDBY_REQUEST)
                ACC_LOG("yt5760b-acc: standby request off=%d\n", state.off);
            observe(&state, event, now);
            if (event == STANDBY_REQUEST)
                continue;
            bool on = event == ACC_ON;
            if (event != ACC_NO_EVENT && on != touch_on) {
                if (!set_touch_gate(gpio, on))
                    goto cleanup;
                touch_on = on;
            }
        }
        drain = !frame.used;
        lamp_poll(now, state.off);
    }
cleanup:
    keylight_cancel(&key);
    if (key.check > 0)
        while (waitpid(key.check, NULL, 0) < 0 && errno == EINTR) {}
}

int main(void)
{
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
                if (lamp.pid > 0) {
                    kill(lamp.pid, SIGKILL);
                    while (waitpid(lamp.pid, NULL, 0) < 0 && errno == EINTR) {}
                }
                lamp.pid = lamp.phase = 0;
                lamp.wanted = lamp.published = -1;
                bridge_cancel();
                quiet_cancel();
                session_cancel();
                gps_release();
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
                ACC_LOG("yt5760b-acc: MCU serial: %s\n", strerror(errno));
            }
        }
        close(gpio);
        sleep(2);
    }
}
