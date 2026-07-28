$ErrorActionPreference="Stop"
$Root=Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$Python=Join-Path $Root ".venv\Scripts\python.exe"
if(-not(Test-Path $Python)){Write-Host "[ERROR] Сначала запустите START_AUTODIAG.bat";Read-Host;exit 1}
& $Python -m app.core.selfcheck
if($LASTEXITCODE -ne 0){Read-Host "Self-check failed";exit $LASTEXITCODE}
& $Python -m pytest -q
if($LASTEXITCODE -ne 0){Read-Host "Tests failed";exit $LASTEXITCODE}
Read-Host "Все проверки пройдены. Enter"
