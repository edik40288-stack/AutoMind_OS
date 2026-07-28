$ErrorActionPreference="Stop"
$Root=Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$Python=Join-Path $Root ".venv\Scripts\python.exe"
if(-not(Test-Path $Python)){Write-Host "[ERROR] Сначала START_AUTODIAG.bat";Read-Host;exit 1}
Write-Host "AutoMind public data connector check"
& $Python -c "from app.integrations.public_vehicle_data import recalls,complaints; print('NHTSA connector imported successfully')"
if($LASTEXITCODE -ne 0){Read-Host "Ошибка";exit 1}
Write-Host "[OK] Коннекторы готовы. Данные загружаются по требованию и кэшируются локально."
Read-Host "Enter"
