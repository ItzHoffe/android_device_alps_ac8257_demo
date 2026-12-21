/* One in-memory session per ignition cycle. The OFF child alone can briefly guard transport teardown.
 * Remember an in-flight STOP before the worker can reach system_server:
 * sleep or a rapid ACC edge can interrupt its reply. */
static struct {
    pid_t pid;
    bool restore, waking, cancelled;
    unsigned stops, tries;
    int64_t due, deadline;
} session;

static void session_cancel(void)
{
    session.cancelled = true;
    if (session.pid > 0 && kill(-session.pid, SIGKILL) < 0)
        kill(session.pid, SIGKILL);
}

static void session_off(void)
{
    if (session.waking) session_cancel();
    session.waking = false;
    session.stops = 0;
    session.due = 0;
}

static void session_on(int64_t now)
{
    if (!session.restore || session.waking) return;
    session_cancel();
    session.waking = true;
    session.tries = 0;
    session.due = now + 1500;
}

static void session_launch(bool start, int64_t now)
{
    if (session.pid > 0) return;
    pid_t pid = fork();
    if (pid == 0) {
        if (setpgid(0,0) || setenv("CLASSPATH","/system/framework/yt5760b-quiet.jar",1))
            _exit(126);
        acc_java_env();
        execl("/system/bin/app_process64","app_process64","/system/bin","R46Session",
              start ? "on" : "off",(char *)NULL);
        _exit(127);
    }
    if (pid < 0) return;
    session.pid = pid;
    setpgid(pid,pid);
    session.cancelled = false;
    session.deadline = now + 5000;
    if (!start) session.restore = true;
}

static void session_poll(int64_t now)
{
    if (session.pid > 0) {
        int status = 0;
        pid_t done = waitpid(session.pid,&status,WNOHANG);
        if (!done || (done < 0 && errno == EINTR)) {
            if (now > session.deadline) session_cancel();
            return;
        }
        session.pid = 0;
        ACC_LOG("yt5760b-acc: R46 session worker status=%d cancelled=%d\n",status,session.cancelled);
        if (!session.cancelled && done > 0 && WIFEXITED(status)) {
            if (session.waking && WEXITSTATUS(status)==0)
                session.restore = false;
            if (!session.waking && session.stops==1 && WEXITSTATUS(status)==4)
                session.restore = false; /* recheck failed before STOP */
        }
    }
    if (!session.waking || !session.restore || now < session.due || session.tries >= 3)
        return;
    session.tries++;
    session.due = now + 3000;
    if (framework_ready()) session_launch(true,now);
}

/* Cover the gap between KEYCODE_SLEEP and the asynchronous R46 STOP.
 * Do not block UART or touch the MCU acknowledgement. The socket only
 * transmits readiness. Only the JVM owns a timed-by-parent Binder token. */
static struct {
    pid_t pid;
    int fd;
    int64_t ready_by, stop_by;
} bridge = {.fd = -1};

static void bridge_cancel(void)
{
    if (bridge.fd >= 0) close(bridge.fd);
    bridge.fd = -1;
    if (bridge.pid > 0 && kill(-bridge.pid, SIGKILL) < 0)
        kill(bridge.pid, SIGKILL);
}

static void bridge_poll(int64_t now)
{
    if (bridge.pid <= 0) return;
    int status;
    pid_t done = waitpid(bridge.pid, &status, WNOHANG);
    if (done > 0 || (done < 0 && errno == ECHILD)) {
        bridge.pid = 0;
        bridge_cancel();
        return;
    }
    if (now >= bridge.stop_by || (bridge.fd >= 0 && now >= bridge.ready_by)) {
        bridge_cancel();
        return;
    }
    if (bridge.fd >= 0) {
        char c;
        ssize_t n = recv(bridge.fd, &c, 1, MSG_DONTWAIT);
        if (n == 1 && c == 'R') {
            close(bridge.fd);
            bridge.fd = -1;
            ACC_LOG("yt5760b-acc: R51 pre-sleep guard ready\n");
        } else if (n >= 0 || (errno != EAGAIN && errno != EINTR)) {
            bridge_cancel();
        }
    }
}

static void bridge_start(int64_t now)
{
    int pair[2];
    bridge_poll(now);
    if (bridge.pid > 0 || socketpair(AF_UNIX, SOCK_STREAM|SOCK_CLOEXEC, 0, pair))
        return;
    pid_t pid = fork();
    if (pid == 0) {
        close(pair[0]);
        if (setpgid(0,0) || dup2(pair[1],1)<0 ||
            setenv("CLASSPATH","/system/framework/yt5760b-quiet.jar",1))
            _exit(126);
        close(pair[1]);
        acc_java_env();
        execl("/system/bin/app_process64","app_process64","/system/bin","R48Drain","guard",(char *)NULL);
        _exit(127);
    }
    close(pair[1]);
    if (pid < 0) { close(pair[0]); return; }
    setpgid(pid,pid);
    bridge.pid = pid;
    bridge.fd = pair[0];
    bridge.ready_by = now + 900;
    bridge.stop_by = now + 14500;
}
