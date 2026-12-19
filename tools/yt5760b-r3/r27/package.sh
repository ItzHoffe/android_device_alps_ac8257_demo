set -eu
sha256sum R27.system.img R27.vendor.img |tee R27.sha256
python3 -u pack.py >pack.log
tail -5 pack.log
python3 -u test27.py >rehearsal.log
cat rehearsal.log
openssl dgst -sha256 -keyform DER -sign /root/.local/share/yt5760b-signing/lineage-17.1/releasekey.pk8 -out OrangeFox.sig OrangeFox.sha256
openssl dgst -sha256 -verify ../public.pem -signature OrangeFox.sig OrangeFox.sha256
sha256sum -c OrangeFox.sha256
