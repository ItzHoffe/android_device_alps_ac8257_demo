# Run from Android before entering OrangeFox. Read only.
$ErrorActionPreference = 'Stop'
$serial = if ($env:ANDROID_SERIAL) { $env:ANDROID_SERIAL } else { throw 'Set ANDROID_SERIAL to the intended head unit first' }
$packages = @(adb -s $serial shell 'pm list packages -U --user 0')
if ($LASTEXITCODE -ne 0) { throw 'Cannot read Android package assignments' }
$owners = @($packages | Where-Object { $_ -match ' uid:10093\s*$' })
if ($owners.Count -ne 1 -or $owners[0].Trim() -cne 'package:org.librehu.headunit uid:10093') {
    throw 'Do not install R38. OpenHeadunit must be the sole package assigned UID 10093.'
}
$mode = adb -s $serial shell getenforce
if ($LASTEXITCODE -ne 0 -or $mode.Trim() -ne 'Enforcing') { throw 'Check SELinux before installing' }
Write-Output 'OpenHeadunit assignment and enforcing mode match. OrangeFox partition preflight is still required.'
