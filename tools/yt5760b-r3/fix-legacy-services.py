import hashlib
import re

def transform(rc, project):
    # Stage the second result in /odm/yt-project.rc with init rc ownership and context.
    assert hashlib.sha256(project).hexdigest() == '9d2c5494acbd93960df2c7f888110281fbcc98a066292d856205646b6acf4bb7'
    old = b'import /vendor/etc/init/hw/init.project.rc'
    assert rc.count(old) == 1
    new = b'import /odm/yt-project.rc'
    sections = re.split(rb'(?m)(?=^(?:on|service) )', project)
    keep = []
    removed = []
    for section in sections:
        if re.search(rb'(?m)^service (?:timash|welink|xycarlife) |^[ \t]*(?:start|stop) (?:timash|welink|xycarlife)\b|^[ \t]*setprop service.carlife.enable 1', section):
            if section.startswith(b'on '):
                commands = [s for s in section.splitlines()[1:] if s.strip() and not s.strip().startswith(b'#')]
                assert len(commands) == 1
            removed.append(section)
        else:
            keep.append(section)
    assert len(removed) == 8
    return rc.replace(old, new.ljust(len(old))), b''.join(keep)
