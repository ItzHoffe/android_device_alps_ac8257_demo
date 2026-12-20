set -euo pipefail
cd merged
export JAVA_HOME=$PWD/prebuilts/jdk/jdk9/linux-x86
export PATH="$JAVA_HOME/bin:$PWD/out/host/linux-x86/bin:$PATH"
mkdir -p out/soong/.temp
export TMPDIR="$PWD/out/soong/.temp"
python3 ../patch.py
python3 - <<'PY'
from pathlib import Path
lines=Path('../cmds').read_text().splitlines()
jar="out/soong/.intermediates/frameworks/base/services/core/services.core.unboosted/android_common/javac/services.core.unboosted.jar"
with open('out/soong/build.ninja') as f:
 for l in f:
  if l.strip()==jar+' $' and next(f).strip()==': g.java.javac $':break
 else:raise ValueError(jar)
 files=[]
 for line in f:
  if line.strip().startswith('|'):break
  files.extend(line.strip().rstrip('$').split())
assert len(files)>900 and all(p.endswith('.java') and Path(p).exists() for p in files),[p for p in files if not Path(p).exists()][:3]
Path(jar+'.rsp').write_text(' '.join(files))
with open('../steps.sh','w') as f:
 for i,expected in [(3507,jar),(3547,'services.core.unboosted.jar'),(3554,'services.core.priorityboosted.jar'),(3610,'services.core.priorityboosted.jar'),(3646,'services.core.jar'),(3650,'/services.jar'),(3669,'zipalign'),(3977,'dex2oat')]:
  cmd=lines[i-1]
  assert expected in cmd and 'out/soong/.intermediates/frameworks/base/services/' in cmd
  print('echo Step',i,file=f)
  print(cmd,file=f)
PY
bash -e ../steps.sh
d=out/soong/.intermediates/frameworks/base/services/services/android_common
cp "$d/aligned/services.jar" ../services.jar
for ext in art odex vdex;do cp "$d/dexpreopt/oat/arm64/javalib.$ext" "../services.$ext"; done
unzip -t ../services.jar
sha256sum ../services.*
