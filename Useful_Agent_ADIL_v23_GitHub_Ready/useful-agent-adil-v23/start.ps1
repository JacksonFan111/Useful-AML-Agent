Set-Location $PSScriptRoot
if (!(Test-Path '.venv\Scripts\python.exe')) { py -3 -m venv .venv; if ($LASTEXITCODE) { exit $LASTEXITCODE } }
& '.venv\Scripts\python.exe' -c 'import fastapi,uvicorn,pydantic,pypdf,docx,openpyxl,pluggy,defusedxml' 2>$null
if ($LASTEXITCODE) { & '.venv\Scripts\python.exe' -m pip install -r requirements.txt; if ($LASTEXITCODE) { exit $LASTEXITCODE } }
Write-Host 'Open http://127.0.0.1:4567 -- Useful Agent; reporting at /reporting'
& '.venv\Scripts\python.exe' -m uvicorn apps.useful_api:app --host 127.0.0.1 --port 4567
