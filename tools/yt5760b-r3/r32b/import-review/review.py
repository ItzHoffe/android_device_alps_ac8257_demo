"""Run with revision 8 system and vendor mounted read-only at sys and ven."""
from pathlib import Path as P
import hashlib, subprocess, os
b=P(os.environ['POLICY_BIN'])
board=P('sys/odm/yt5760b-init.ac8257.rc')
usb=P('sys/odm/yt-project.rc')
power=P('ven/etc/init/merged_hal_service.rc')
ago=P('ven/etc/init/hw/init.ago.rc')
policy=P('ven/etc/selinux/precompiled_sepolicy')
for f,h in {
 board:'7b4eeef1997975916d621fbc8bcc4c6573fede01d919dbfcc6cb1aa0bf31cea1',
 usb:'59dfd2eb0ff816a7e3f799eff3b97707da12c1678a326001b3435c1c042d6acc',
 power:'858cbec3c5350ffed0513acea1938200295c06f72eff17328847d5e28bc890ca',
 ago:'69a9a7f45022f26cd5be06830904c58a8d93f5ec14747e77c4bb32954407cc6f',
 policy:'d3bf5bdea0aad30a07b900689ca1992ae2ef7bea42205e9cd4b0e41f088dd270'
}.items():
 assert hashlib.sha256(f.read_bytes()).hexdigest()==h,f
for domain,label,ops in [('vendor_init','media_rw_data_file',['create','setattr']),
                         ('vendor_init','logmuch_data_file',['create','setattr','search','add_name']),
                         ('logd','logmuch_data_file',['create','setattr','search','add_name'])]:
 for op in ops:
  subprocess.run([b/'sepolicy-analyze',policy,'neverallow','-n',
                  f'neverallow {domain} {label}:dir {op};'],check=True)
print('10 denied access controls verified')
assert 'ro.vendor.rc=/vendor/etc/init/hw/' in P('ven/default.prop').read_text().splitlines()
missing=['/FWUpgradeInit.rc','/vendor/etc/init/hw/init.aee.rc','/system/etc/init/hw/init.aee.rc',
         '${ro.vendor.rc}init.volte.rc','${ro.vendor.rc}init.mal.rc']
for path in missing:
 path=path.replace('${ro.vendor.rc}','/vendor/etc/init/hw/')
 f=P('ven')/path[8:] if path.startswith('/vendor/') else P('sys')/path[1:]
 assert not os.path.lexists(f),f
pwr='vendor.mediatek.hardware.power@2.0-init.rc'
assert P('ven/etc/init',pwr).is_file()
assert P('ven/etc/init/hw/init.ac8257.usb.rc').is_file()
assert not any(os.path.lexists(P('sys',f)) for f in [pwr,'init.ac8257.usb.rc'])
assert 'import /odm/yt5760b-init.ac8257.rc' in P('sys/init.rc').read_text()
assert 'mkdir /data/misc/logd 0700 logd log' in P('sys/system/etc/init/logcatd.rc').read_text()
fstab=P('sys/odm/yt5760b-fstab.ac8257').read_text()
assert 'internal_sdcard' not in fstab and all('voldmanaged='+s in fstab for s in ('sdcard1','usbotg'))
assert 'wait /only_for_timeout 1' in P('ven/etc/init/init.volte_imsm_93.rc').read_text()
edits={
 board:['import '+p for p in missing]+[
 'mkdir /mnt/media_rw/internal_sdcard 0777 root root',
 '# We chown/chmod /mnt/media_rw/internal_sdcard so because mount is run as root + defaults',
 'chmod 0777 /mnt/media_rw/internal_sdcard','# android log much','mkdir /data/misc/log 0755 logd logd'],
 usb:['import init.ac8257.usb.rc'],
 power:['import '+pwr],
 ago:['write /proc/sys/vm/swappiness 150']}
for f,remove in edits.items():
 lines=f.read_bytes().decode().splitlines(True)
 norm=[' '.join(l.split()) for l in lines]
 assert all(norm.count(x)==1 for x in remove),f
 text=''.join(l for l,n in zip(lines,norm) if n not in remove)
 if f==board:
  paths=[l.strip() for l in text.splitlines() if l.startswith('import ')]
  assert paths==['import ${ro.vendor.rc}init.connectivity.rc','import /vendor/etc/init/hw/init.ac8257.usb.rc',
                 'import /odm/yt-project.rc','import ${ro.vendor.rc}init.ago.rc','import ${ro.vendor.rc}init.modem.rc']
  assert 'sw_wp_en' in text
 if f==ago:
  assert 'swapon_all /vendor/etc/fstab.enableswap' in text and 'comp_algorithm lz4' in text
  assert text.count('memory.swappiness 100')==3
 out=P('candidate')/f
 out.parent.mkdir(parents=True,exist_ok=True)
 out.write_bytes(text.encode())
 for path in (f,out):
  subprocess.run([b/'host_init_verifier',path],check=True)
 print(f,hashlib.sha256(out.read_bytes()).hexdigest())
print('Four init scripts verified')
