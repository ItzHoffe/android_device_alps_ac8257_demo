def transform(rc):
    # V7 builds SCHEDPLUS, but only policy0 repeatedly rejects it with EINVAL.
    line = b'    write /sys/devices/system/cpu/cpufreq/policy0/scaling_governor "schedplus"'
    assert rc.count(line) == 1
    return rc.replace(line, b'#' + line[1:])
