@echo off
cd /d "%~dp0..\.."
pip install -r backend\requirements.txt -q
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
pause
