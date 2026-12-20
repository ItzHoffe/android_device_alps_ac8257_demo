from pathlib import Path as P
exec(P('checks36.py').read_text().split("check('network_stack'")[0])
check('network_stack','self','capability','net_admin','deny','../r40sleep/policy.bin')
check('network_stack','self','capability','net_admin')
check('network_stack','self','udp_socket','ioctl')
for dom in ('untrusted_app','platform_app','priv_app'):
 check(dom,'self','capability','net_admin','deny')
check('network_stack','self','capability','sys_admin','deny')
print('DHCP capability checks passed')
