@echo off
cd /d "%~dp0"
where py >nul 2>&1 || (echo Install Python 3.11 or 3.12 from python.org first. & pause & exit /b 1)
if not exist .venv\Scripts\python.exe py -3 -m venv .venv || exit /b 1
.venv\Scripts\python.exe -c "import fastapi,uvicorn,pydantic,pypdf,docx,openpyxl,pluggy,defusedxml" >nul 2>&1 || (.venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1)
echo Open http://127.0.0.1:4567 -- Useful Agent; Reporting at /reporting
.venv\Scripts\python.exe -m uvicorn apps.useful_api:app --host 127.0.0.1 --port 4567
