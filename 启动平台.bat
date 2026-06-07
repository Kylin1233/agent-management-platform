@echo off
chcp 65001 >nul 2>&1
cd /d "%~dp0"
title AgentHub - 智能体管理平台

echo.
echo  ============================================
echo     AgentHub 企业级智能体管理平台 MVP
echo  ============================================
echo.

echo  [1/3] 检查环境...
where python >nul 2>&1
if errorlevel 1 (
    echo  [错误] 未检测到 Python
    pause
    exit /b 1
)
python --version
echo.

echo  [2/3] 初始化数据...
python mock_data.py
if errorlevel 1 (
    echo  [错误] 数据初始化失败
    pause
    exit /b 1
)
echo  数据就绪
echo.

echo  [3/3] 启动平台...
echo.
echo  ============================================
echo     浏览器将自动打开：http://localhost:8501
echo     关闭此窗口即可停止服务
echo  ============================================
echo.

start "" "http://localhost:8501"
streamlit run app.py --server.port 8501 --server.headless true --browser.gatherUsageStats false

pause
