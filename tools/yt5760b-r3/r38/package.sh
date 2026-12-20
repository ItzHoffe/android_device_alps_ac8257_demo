set -euo pipefail
python3 prepare38.py
python3 prepare.py
python3 faster.py
python3 -u pack.py >pack.log
cmp ../r37/R25m.sha256 R25m.sha256
python3 -u test32.py | tee rehearsal.log
openssl dgst -sha256 -keyform DER -sign "${SIGNING_KEY:?}" -out OrangeFox.sig OrangeFox.sha256
openssl dgst -sha256 -verify ../public.pem -signature OrangeFox.sig OrangeFox.sha256
sha256sum -c OrangeFox.sha256
