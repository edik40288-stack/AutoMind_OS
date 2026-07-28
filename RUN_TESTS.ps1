$Root=Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
& ".venv\Scripts\python.exe" -m pytest -q
Read-Host "Enter"
