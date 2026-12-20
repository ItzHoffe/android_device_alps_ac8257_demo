"""Prepare a temporary fast launcher from an already verified OrangeFox installer.
Keep the ZIP, range list, target hashes and every write unchanged.
Stage the matching helper as /tmp/foxhash34, mode 0700. Run in OrangeFox R2.
"""
import hashlib,sys,pathlib,re
P=pathlib.Path
helper='1d4b895fdc12235ea0b345f15aaebc168c10d7ffaf4cc3385aba6dac48ea0200'
def convert(src):
    assert src.count('readpart(){')==1 and src.count('digest() {')==1
    assert 'f676676439aa85c95b32aeafc9bd85164e569d5c4ed97d00b46e44fc1190372c' in src
    assert 'Unexpected vbmeta' in src and 'Unexpected boot image' in src
    start=src.index('readpart(){')
    end=src.index('\n}',start)+2
    old=src[start:end]
    assert 'skip=$((idx*16)) count=16' in old and 'actual=$(digest "$scratch/part")' in old
    pre=src[:start]
    head=pre.index('digest() {')
    tail=pre.index('\n',head)
    # Bootstrap the helper with the original sha256sum. Incoming script must already
    # be authenticated. Never take a hash from an unauthenticated ZIP entry.
    boot=pre[head:tail]+'''
fast=/tmp/foxhash34
[ "$(digest "$fast")" = @HASH@ ] || fail "Verifier mismatch"
[ "$(digest /dev/block/by-name/recovery)" = f676676439aa85c95b32aeafc9bd85164e569d5c4ed97d00b46e44fc1190372c ] || fail "Fast verifier needs OrangeFox R2"
digest() { "$fast" "$1"; }'''.replace('@HASH@',helper)
    read='''readpart(){
 actual=$("$fast" "$dev" "$idx") || fail "Cannot read $part $idx"
}'''
    result=pre[:head]+boot+pre[tail:]+read+src[end:]
    assert result.split("<<'LIST'")[1].split('\nLIST')[0]==src.split("<<'LIST'")[1].split('\nLIST')[0]
    assert result[result.index('extract(){'):]==src[src.index('extract(){'):]
    return result
if __name__=='__main__':
    source,destination=sys.argv[1:]
    data=convert(P(source).read_text()).encode()
    with P(destination).open('xb') as f:f.write(data)
    print(hashlib.sha256(data).hexdigest())

