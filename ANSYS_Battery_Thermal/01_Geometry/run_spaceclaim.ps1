# Menjalankan BUILD_GEOMETRY.py. SpaceClaim yang dibuka di sini ditutup setelah log selesai.
$root = Split-Path $PSScriptRoot -Parent
$env:BT_ROOT = $root
$log = Join-Path $root '17_Test_Logs\spaceclaim_geometry.log'
if (Test-Path $log) { Remove-Item $log }
$exe = Join-Path $env:AWP_ROOT241 'scdm\SpaceClaim.exe'
$p = Start-Process $exe -PassThru -ArgumentList "/RunScript=`"$PSScriptRoot\BUILD_GEOMETRY.py`"",'/Headless=True','/Splash=False','/Welcome=False','/ExitAfterScript=True'
for ($i = 0; $i -lt 100; $i++) {
    Start-Sleep 1
    if ((Test-Path $log) -and (Select-String -Path $log -Pattern '^(DONE|FAILED)' -Quiet)) { break }
    if ($p.HasExited) { break }
}
if (-not $p.HasExited) { Start-Sleep 1; Stop-Process -Id $p.Id -Force -Confirm:$false }
Get-Content $log
