$startup = [Environment]::GetFolderPath("Startup")
$removed = 0

foreach ($name in @("OpenBar-Ticker.lnk", "OpenBar悬浮价格.lnk")) {
    $path = Join-Path $startup $name
    if (Test-Path $path) {
        Remove-Item -LiteralPath $path -Force
        Write-Host "[OK] Removed startup shortcut: $path" -ForegroundColor Green
        $removed++
    }
}

if ($removed -eq 0) {
    Write-Host "[INFO] No OpenBar Ticker startup shortcut found in $startup" -ForegroundColor Cyan
}
