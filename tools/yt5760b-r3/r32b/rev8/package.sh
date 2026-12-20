set -euo pipefail
: "${SIGNING_KEY:?Set the local release key path}"
sed "s/'R32B'/'R32B-rev8'/g" ../r32b/pack.py >pack.py
grep -q R32B-rev8 pack.py
cp ../r32b/test32.py .
python3 -u pack.py >pack.log
tail -5 pack.log
cmp ../r32/R25m.sha256 R25m.sha256
python3 -u test32.py | tee rehearsal.log
openssl dgst -sha256 -keyform DER -sign "$SIGNING_KEY" -out OrangeFox.sig OrangeFox.sha256
openssl dgst -sha256 -verify ../public.pem -signature OrangeFox.sig OrangeFox.sha256
sha256sum -c OrangeFox.sha256
