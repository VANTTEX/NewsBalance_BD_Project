Write-Host "=== NewsBalance ===" -ForegroundColor Cyan
Set-Location $PSScriptRoot

Write-Host "[1/2] Docker (Kafka + MongoDB)..." -ForegroundColor Yellow
docker-compose up -d 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "  Docker не запущен или недоступен, пропускаю..." -ForegroundColor DarkGray
}

Write-Host "[2/2] Streamlit UI..." -ForegroundColor Yellow
Write-Host ""
streamlit run .\ui\app.py --server.headless true
