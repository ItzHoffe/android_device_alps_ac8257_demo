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

static void session_launch(bool start, int64_t now, bool defer_receiver)
{
    if (session.pid > 0) return;
    pid_t pid = fork();
    if (pid == 0) {
        if (setpgid(0,0) || setenv("CLASSPATH","/system/framework/yt5760b-quiet.jar",1))
            _exit(126);
        acc_java_env();
        execl("/system/bin/app_process64","app_process64","/system/bin","R46Session",
              start ? "on" : (defer_receiver ? "off-boot" : "off"),(char *)NULL);
        _exit(127);
    }
    if (pid < 0) return;
    session.pid = pid;
    setpgid(pid,pid);
    session.cancelled = false;
    session.deadline = now + (start ? 5000 : 7000);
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
            if (!session.waking && WEXITSTATUS(status)==23) quiet.delivered = true;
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
    if (framework_ready()) session_launch(true,now,false);
}
