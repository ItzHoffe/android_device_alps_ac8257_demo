from pathlib import Path as P
exec(P('checks36.py').read_text().split("check('network_stack'")[0])
t='vendor_yt39_agps_probe_prop'
for op in ('read','open','getattr','map'):
 check('mtk_agpsd',t,'file',op)
 check('mtk_agpsd','default_prop','file',op,'deny')
 check('untrusted_app',t,'file',op,'deny')
check('mtk_agpsd',t,'property_service','set','deny')
check('mtk_agpsd',t,'file','write','deny')
check('vendor_init','system_data_file','dir','setattr','deny')
print('Legacy probes read-only. Generic access stays denied.')
