/* Included after framework_ready(). Only checksum-validated lamp edges enter
 * this worker. No writes to the MCU, LCD power lines, or raw PMIC registers. */
static struct {
    int wanted, published, sending, phase, failures;
    pid_t pid;
    int64_t deadline, next;
} lamp = { .wanted = -1, .published = -1 };

static void lamp_edge(int value, int64_t now)
{
    if (lamp.wanted == value)
        return;
    lamp.wanted = value;
    lamp.failures = 0;
    lamp.next = now + 100;
    ACC_LOG("R60 MCU Headlamp=%d\n", value);
}

static void lamp_poll(int64_t now, bool off)
{
    if (lamp.pid > 0) {
        int status = 0;
        pid_t done = waitpid(lamp.pid, &status, WNOHANG);
        if (!done) {
            if (off || now >= lamp.deadline)
                kill(lamp.pid, SIGKILL);
            return;
        }
        if (done < 0 && errno == EINTR)
            return;
        lamp.pid = 0;
        if (done < 0 || !WIFEXITED(status) || WEXITSTATUS(status)) {
            lamp.published = -1;
            lamp.phase = 0;
            if (!off) ++lamp.failures;
            lamp.next = now + 1000;
            ACC_LOG("R60 illumination worker failed status=%d\n",status);
        } else if (lamp.phase == 0) {
            lamp.published = -1;
            lamp.phase = lamp.sending == lamp.wanted;
        } else {
            lamp.published = lamp.sending;
            lamp.phase = 0;
            ACC_LOG("R60 lamplet_state=%d delivered\n",lamp.published);
        }
    }
    if (off || lamp.wanted < 0 || lamp.wanted == lamp.published ||
        lamp.failures >= 3 || now < lamp.next || !framework_ready())
        return;
    if (lamp.sending != lamp.wanted)
        lamp.phase = 0;
    lamp.sending = lamp.wanted;
    lamp.pid = fork();
    if (!lamp.pid) {
        const char *level = lamp.sending ? "1" : "0";
        if (!lamp.phase)
            execl("/system/bin/cmd","cmd","settings","--user","0","put",
                  "system","Headlamp",level,(char *)NULL);
        else
            execl("/system/bin/cmd","cmd","activity","broadcast","--user","0",
                  "--receiver-registered-only","-a","xy.xygala.lamplet",
                  "--ei","lamplet_state",level,(char *)NULL);
        _exit(127);
    }
    lamp.deadline = now + 2500;
    if (lamp.pid < 0) {
        ++lamp.failures;
        lamp.next = now + 1000;
    }
}

/* PvCanset ColorfulLight.SendToMcu, preview mode only.
 * NewkeypadMonitor strips the app length and frames 7 payload bytes.
 * Unit-specific backup, record 4, offsets 55..58 and 27.
 * Preserve RGB selection on both edges. Black on OFF is a test
 * hypothesis. Clear steady override without disabling RGB routing.
 * Never apply on another board without checking IR/encoder routing. */
static bool rgb_preview(int fd, bool on)
{
    uint8_t frame[] = {0x5a,0xa5,8,11,1,on ? 255 : 0,on ? 240 : 0,0,on ? 3 : 1,100,0};
    for (size_t i=3; i<sizeof(frame)-1; ++i)
        frame[sizeof(frame)-1] -= frame[i];
    ssize_t sent;
    do { sent=write(fd,frame,sizeof(frame)); } while(sent<0 && errno==EINTR);
    ACC_LOG("R61B factory lamp preview on=%d TX %zd/11\n",on,sent);
    return sent==(ssize_t)sizeof(frame);
}

struct keylight {
    pid_t check;
    int64_t due, deadline;
    unsigned tries;
    bool lit, cancelled;
};

static void keylight_cancel(struct keylight *k)
{
    k->due = 0;
    if (k->check > 0) {
        k->cancelled = true;
        kill(-k->check, SIGKILL);
        kill(k->check, SIGKILL);
    }
}

static void keylight_schedule(struct keylight *k, int64_t now)
{
    keylight_cancel(k);
    k->tries = 0;
    k->due = now + 2500;
}

static void keylight_poll(struct keylight *k, int fd, int64_t now, bool idle,
                          bool off, bool can_write)
{
    if (off && (k->due || k->check > 0))
        keylight_cancel(k);
    if (k->check > 0) {
        int status = 0;
        pid_t done = waitpid(k->check, &status, WNOHANG);
        if (!done) {
            if (now >= k->deadline) {
                keylight_cancel(k);
                ACC_LOG("R60 display query timed out\n");
            }
            return;
        }
        if (done < 0 && errno == EINTR) return;
        k->check = 0;
        if (k->cancelled || off || !can_write) return;
        struct pollfd p = { .fd=fd, .events=POLLIN };
        if (done < 0 || !WIFEXITED(status) || WEXITSTATUS(status) ||
            !idle || poll(&p,1,0) != 0) {
            if (k->tries < 3) k->due = now + 1500;
            else ACC_LOG("R60 display/serial not ready, skipping keylight\n");
            return;
        }
        if (rgb_preview(fd,true)) k->lit=true;
        return;
    }
    if (!idle || !can_write || !framework_ready()) return;
    if (off) {
        if (k->lit) {
            rgb_preview(fd,false);
            k->lit = false;
        }
        return;
    }
    if (!k->due || now < k->due) return;
    k->due = 0;
    ++k->tries;
    k->cancelled = false;
    k->deadline = now + 2000;
    k->check = fork();
    if (!k->check) {
        if (setpgid(0,0)) _exit(126);
        close(STDERR_FILENO);
        execl("/system/bin/sh","sh","-c",
              "dumpsys power | grep -q '^ *Display Power: state=ON$'",(char *)NULL);
        _exit(127);
    }
    if (k->check > 0) setpgid(k->check,k->check);
}
