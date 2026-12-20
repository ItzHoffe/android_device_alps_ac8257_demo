from pathlib import Path as P
exec(P('checks36.py').read_text().split("check('network_stack'")[0])
for op in ['read','write','open','ioctl','getattr']:
 check('untrusted_app','sw_sync_device','chr_file',op)
for op in ['execute','setattr','map','unlink']:
 check('untrusted_app','sw_sync_device','chr_file',op,'deny')
for op in ['read','write','open']:
 check('untrusted_app','debugfs','file',op,'deny')
check('mediacodec','vendor_yt37_keyframe_prop','file','read')
check('mediacodec','vendor_yt37_keyframe_prop','property_service','set','deny')
print('Sync device and keyframe access checked, generic debugfs remains denied')
