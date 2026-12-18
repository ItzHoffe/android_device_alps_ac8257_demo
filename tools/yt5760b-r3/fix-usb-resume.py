def transform(rc):
    # Vendor init.ac8257.usb.rc owns adb-only with ACM either enabled or disabled.
    # Preserve start adbd, teardown and all composite gadget modes.
    trigger = b'on property:sys.usb.ffs.ready=1 && property:sys.usb.config=adb && property:sys.usb.configfs=1'
    assert rc.count(trigger) == 1
    pos = rc.index(trigger)
    end = rc.index(b'\n\n', pos)
    action = rc[pos:end]
    assert action.count(b'/UDC ') == 1 and len(action.splitlines()) == 5
    disabled = b'\n'.join(b'#' + row[1:] for row in action.splitlines())
    return rc[:pos] + disabled + rc[end:]
