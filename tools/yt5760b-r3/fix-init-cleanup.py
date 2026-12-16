def transform(rc):
    # Keep the existing property-change trigger. Do not expand an absent UART property at boot.
    cpu = b'    copy /vendor/protect_f/cpuinfo /proc/cpuinfo'
    uart = b'    write /proc/mtprintk ${persist.vendor.uartconsole.enable}'
    assert rc.count(cpu) == 1 and rc.count(uart) == 2
    assert b'on property:persist.vendor.uartconsole.enable=*\n' + uart in rc
    start = rc.rindex(uart)
    return (rc[:start] + b'#' + rc[start+1:]).replace(cpu, b'#' + cpu[1:])
