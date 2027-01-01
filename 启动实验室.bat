@echo off
chcp 65001 >nul
cd /d "%~dp0"
if defined CONDA_EXE if exist "%CONDA_EXE%" goto conda_env
where conda >nul 2>nul
if not errorlevel 1 (
    set "CONDA_EXE=conda"
    goto conda_env
)
if exist "D:\anaconda3\Scripts\conda.exe" (
    set "CONDA_EXE=D:\anaconda3\Scripts\conda.exe"
    goto conda_env
)
echo 未找到 Conda，请在 Anaconda Prompt 中运行本脚本，或按 README.md 安装环境。
pause
exit /b 1
:conda_env
echo 浏览器访问 http://127.0.0.1:8080
call "%CONDA_EXE%" run --no-capture-output -n malus_lab python app.py %*
pause
