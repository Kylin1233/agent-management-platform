@echo off
cd /d "%~dp0"
chcp 65001 >nul 2>&1
title AgentHub

echo.
echo  ============================================
echo     AgentHub - Smart Agent Management Platform
echo  ============================================
echo.

echo  [1/3] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python not found. Please install Python 3.9+
    pause
    exit /b 1
)
echo  OK
echo.

echo  [2/3] Initializing data...
python mock_data.py
if errorlevel 1 (
    echo  [ERROR] Data init failed.
    pause
    exit /b 1
)
echo  OK
echo.

echo  [3/3] Starting platform...
echo.
echo  ============================================
echo     Open browser: http://localhost:8501
echo     Close this window to stop.
echo  ============================================
echo.

timeout /t 2 /nobreak >nul
start "" http://localhost:8501
python -m streamlit run app.py --server.port 8501 --server.headless true --browser.gatherUsageStats false

pause
