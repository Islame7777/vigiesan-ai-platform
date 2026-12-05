param([switch]$Streamlit)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
$py = Join-Path $root ".venv\Scripts\python.exe"
docker compose up -d
Start-Process powershell -ArgumentList "-NoExit","-Command","cd '$root\src'; & '$py' -m uvicorn api:app --port 8010"
if ($Streamlit) {
    Start-Process powershell -ArgumentList "-NoExit","-Command","cd '$root'; & '$py' -m streamlit run src/app.py"
}
Write-Host "Qdrant et API lances. Verification : curl.exe http://localhost:8010/health"
