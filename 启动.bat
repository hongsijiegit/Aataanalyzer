@echo off
chcp 65001 >nul
title DataAnalyzer - 本地数据分析工具
echo ==================================================
echo   DataAnalyzer - 本地数据分析工具
echo ==================================================
echo.

:: 检查 Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python，请先安装 Python 3.9 以上版本
    echo 下载地址: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

echo Python 已检测到
echo.

:: 检查依赖
pip show Flask >nul 2>&1
if %errorlevel% neq 0 (
    echo [提示] 正在安装依赖包，首次运行请耐心等待...
    pip install -r requirements.txt -q
    echo [完成] 依赖安装完毕
    echo.
)

:: 启动应用
echo 正在启动服务...
start http://127.0.0.1:5000
python app.py

pause
