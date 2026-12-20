from pathlib import Path as P
exec(P('../r34/checks.py').read_text().split('checks=set()')[0])
def check(src,target,cls,op,expected='allow',policy='policy.bin'):
 assert result(policy,src,target,cls,op)==expected,(src,target,cls,op)
check('network_stack','self','capability','net_raw','deny','../r35/policy.bin')
check('network_stack','self','capability','net_raw')
check('network_stack','self','capability','net_bind_service')
for op in ['create','read','write','bind','setopt','connect']:
 check('network_stack','self','udp_socket',op)
for op in ['create','read','write','bind','setopt']:
 check('network_stack','self','packet_socket',op)
for prop in ['vendor_yt36_anw_prop']:
 check('vendor_init',prop,'property_service','set')
 for op in ['open','getattr','read','map']:check('mediacodec',prop,'file',op)
 for src in ['mediacodec','untrusted_app','shell']:check(src,prop,'property_service','set','deny')
check('untrusted_app','self','capability','net_raw','deny')
check('mediacodec','default_prop','file','read','deny')
print('DHCP/raw packet and dedicated hardware decoder property controls passed')
