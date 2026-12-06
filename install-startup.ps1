param(
    [switch]$WithOpenBar,
    [string]$OpenBarExe = ""
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$tickerScript = Join-Path $scriptDir "openbar_ticker.pyw"
if (-not (Test-Path $tickerScript)) {
    throw "Cannot find openbar_ticker.pyw in $scriptDir"
}

$pyw = Get-Command pythonw.exe -ErrorAction SilentlyContinue
if (-not $pyw) {
    $pyw = Get-Command pyw.exe -ErrorAction SilentlyContinue
}
if (-not $pyw) {
    throw "Neither pythonw.exe nor pyw.exe was found in PATH. Please install Python 3.10+."
}

$startup = [Environment]::GetFolderPath("Startup")
$ws = New-Object -ComObject WScript.Shell

$tickerLnk = Join-Path $startup "OpenBar-Ticker.lnk"
$sc = $ws.CreateShortcut($tickerLnk)
$sc.TargetPath = $pyw.Source
$sc.Arguments = "`"$tickerScript`""
$sc.WorkingDirectory = $scriptDir
$sc.Description = "OpenBar Always-on-Top Floating Price Ticker"
$sc.Save()

Write-Host "[OK] Startup shortcut created: $tickerLnk" -ForegroundColor Green

if ($WithOpenBar) {
    if (-not $OpenBarExe) {
        $proc = Get-Process -Name "OpenBar" -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($proc) {
            try { $OpenBarExe = $proc.MainModule.FileName } catch {}
        }
    }
    if ($OpenBarExe -and (Test-Path $OpenBarExe)) {
        $obLnk = Join-Path $startup "OpenBar.lnk"
        $scOb = $ws.CreateShortcut($obLnk)
        $scOb.TargetPath = $OpenBarExe
        $scOb.WorkingDirectory = Split-Path -Parent $OpenBarExe
        $scOb.Description = "OpenBar K-Line Chart"
        $scOb.Save()
        Write-Host "[OK] OpenBar startup shortcut created: $obLnk" -ForegroundColor Green
    } else {
        Write-Host "[WARN] OpenBar.exe was not found automatically. Run OpenBar first or pass -OpenBarExe '<path>'." -ForegroundColor Yellow
    }
}
