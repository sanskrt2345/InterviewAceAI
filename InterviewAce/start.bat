@echo off
start "Backend" /d "%~dp0backend" cmd /k "(if not exist venv python -m venv venv) && venv\Scripts\activate && pip install -r requirements.txt && uvicorn main:app --reload"
start "Frontend" /d "%~dp0frontend" cmd /k "npm install && npm run dev"
