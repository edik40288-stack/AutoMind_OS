$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

function Fail([string]$Message) {
    Write-Host ""
    Write-Host "[ERROR] $Message" -ForegroundColor Red
    Read-Host "Нажмите Enter для выхода"
    exit 1
}

function Quote-ProcessArgument([string]$Value) {
    if ($null -eq $Value) { return '""' }
    if ($Value -notmatch '[\s"]') { return $Value }

    $escaped = $Value -replace '(\\*)"', '$1$1\"'
    $escaped = $escaped -replace '(\\+)$', '$1$1'
    return '"' + $escaped + '"'
}

function Run-ProcessChecked {
    param(
        [Parameter(Mandatory=$true)][string]$FilePath,
        [Parameter(Mandatory=$true)][string[]]$Arguments
    )

    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $FilePath
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $false
    $psi.RedirectStandardError = $false
    $psi.CreateNoWindow = $false
    $psi.Arguments = (($Arguments | ForEach-Object { Quote-ProcessArgument $_ }) -join " ")

    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $psi

    if (-not $process.Start()) {
        Fail "Не удалось запустить $FilePath"
    }

    $process.WaitForExit()
    if ($process.ExitCode -ne 0) {
        Fail "Команда завершилась с кодом $($process.ExitCode)"
    }
}

Write-Host ""
Write-Host "AUTOMIND OS PRODUCTION 2026" -ForegroundColor Cyan
Write-Host "Локальная диагностическая система, режим только чтение"
Write-Host ""

$Python = $null
foreach ($candidate in @("py.exe", "python.exe")) {
    $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($cmd) {
        $Python = $cmd.Source
        break
    }
}
if (-not $Python) {
    Fail "Python не найден. Установите Python 3.11 или 3.12 и включите Add Python to PATH."
}

$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host ">> Создание виртуального окружения"
    Run-ProcessChecked -FilePath $Python -Arguments @("-m", "venv", ".venv")
}

Write-Host ">> Установка и проверка зависимостей"
Run-ProcessChecked -FilePath $VenvPython -Arguments @(
    "-m", "pip", "install",
    "-r", "requirements.txt",
    "--disable-pip-version-check"
)

if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }
$Port = 8765
$Url = "http://127.0.0.1:$Port"

Write-Host ""
Write-Host "[OK] Интерфейс: $Url" -ForegroundColor Green
Write-Host "[OK] Для остановки нажмите Ctrl+C" -ForegroundColor Green
Write-Host ""

$browserJob = Start-Job -ScriptBlock {
    param($TargetUrl)
    Start-Sleep -Seconds 2
    Start-Process $TargetUrl
} -ArgumentList $Url

try {
    & $VenvPython -m uvicorn app.main:app --host 127.0.0.1 --port $Port
}
finally {
    Remove-Job $browserJob -Force -ErrorAction SilentlyContinue
}
