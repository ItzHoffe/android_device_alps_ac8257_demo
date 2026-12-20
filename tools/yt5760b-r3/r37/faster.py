from pathlib import Path as P
from hashlib import sha256
binary=P('../fastverify/foxhash').read_bytes()
expected='1d4b895fdc12235ea0b345f15aaebc168c10d7ffaf4cc3385aba6dac48ea0200'
assert sha256(binary).hexdigest()==expected
def convert(src):
 start=src.index('readpart(){')
 end=src.index('\n}',start)+2
 s=src[:start]+'''readpart(){
 actual=$("$fast" "$dev" "$idx") || fail "Cannot read $part $idx"
}'''+src[end:]
 s=s.replace('trap \'rm -f "$scratch/part"', 'trap \'rm -f "$scratch/foxhash" "$scratch/part"')
 before='cat > "$scratch/list"'
 assert s.count(before)==1
 s=s.replace(before,'''[ "$recovery_hash" = f676676439aa85c95b32aeafc9bd85164e569d5c4ed97d00b46e44fc1190372c ] || fail "Requires OrangeFox R2"
fast="$scratch/foxhash"
unzip -p "$zip" foxhash >"$fast" || fail "Missing verifier"
[ "$(digest "$fast")" = '''+expected+''' ] || fail "Bad verifier"
chmod 0700 "$fast" || fail "Cannot prepare verifier"
digest(){ "$fast" "$1"; }
'''+before)
 i=s.index('while read -r part idx source target; do')
 j=s.index('done < "$scratch/list"',i)+len('done < "$scratch/list"')
 block=s[i:j]
 condition=next(l for l in block.splitlines() if 'Unexpected $part range' in l)
 payload=' [ "$source" = "$target" ] || extract' if '|| extract' in block else ''
 s=s[:i]+'''batch(){
 failed=0
 for job in $jobs; do wait "$job" || failed=1; done
 [ "$failed" = 0 ] || fail "Range validation failed"
 jobs=
 count=0
}
jobs=
count=0
total=0
while read -r part idx source target; do
 select_device
 (
  readpart
  '''+condition+'''
 ) &
 jobs="$jobs $!"
 count=$((count+1))
 total=$((total+1))
 if [ "$count" = 4 ]; then batch; fi
 if [ $((total%32)) = 0 ]; then say "Checked $total/242 ranges"; fi
done < "$scratch/list"
batch
[ "$total" = 242 ] || fail "Range count"
idle
while read -r part idx source target; do
 :
'''+payload+'''
done < "$scratch/list"
idle'''+s[j:]
 if 'Final image mismatch' in s:
  line=next(l for l in s.splitlines() if 'Final image mismatch' in l)
  a,b=line.split(' || fail')[0].split(' && ')
  s=s.replace(line,'say "Verifying complete images"\n( '+a+' ) &\njobs=$!\n( '+b+' ) &\njobs="$jobs $!"\nbatch\nidle')
 assert s.split("<<'LIST'")[1].split('\nLIST')[0]==src.split("<<'LIST'")[1].split('\nLIST')[0]
 assert 'rm -f "$scratch/foxhash"' in s
 assert s.count('of="$dev"')==src.count('of="$dev"')
 return s

if __name__=='__main__':
 p=P('pack.py')
 s=p.read_text()
 assert 'from faster' not in s
 s=s.replace(" subprocess.run(['sh','-n']", " from faster import convert,binary\n s=convert(s)\n z.writestr('foxhash',binary)\n subprocess.run(['sh','-n']").replace('==2+(0 if pre','==3+(0 if pre')
 p.write_text(s)
 p=P('test32.py')
 s=p.read_text().replace(" a=subprocess.run(['sh'",''' prefix+='fast='+str(P('../fastverify/hosthash').resolve())+'\\ndigest(){ "$fast" "$1"; }\\n'
 a=subprocess.run(['sh' ''')
 p.write_text(s)
