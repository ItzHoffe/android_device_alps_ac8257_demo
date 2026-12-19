import re,csv,collections
from pathlib import Path
src=Path('../YT5760B-R28/dmesg28.txt').read_text()
events=collections.Counter(re.findall(r'denied +\{ (\w+) \} for property=(\S+).*?scontext=u:r:([^:]+).*?tcontext=u:object_r:([^:]+)',src))
with open('property-review.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerow(['operation','property','source','target','count','decision'])
 for (op,key,domain,label),count in sorted(events.items()):
  decision='Keep denied pending a consumer and a dedicated label'
  if domain=='bpfloader' and key=='bpf.progs_loaded':decision='Restore Android 10 loader completion permission'
  if label=='ctl_start_prop':decision='Keep denied. No evidence that external modem logging is required'
  if op=='read' and label=='system_prop':decision='Keep denied. No confirmed startup requirement for PPPoE or MBIM flags'
  if op=='read' and label=='radio_prop':decision='Keep denied. Avoid access to the full radio property group for test SIM flags'
  w.writerow([op,key,domain,label,count,decision])
print(collections.Counter((op,domain,label) for op,k,domain,label in events))
print([(op,k) for op,k,d,l in events if op!='set'][:12])
