@echo off
chcp 65001 >nul
REM =============================================================
REM  重要事项提醒系统 - 打包脚本
REM  产物：dist\重要事项提醒系统.exe
REM =============================================================

setlocal

cd /d "%~dp0"

echo [1/3] 生成图标...
if not exist assets\icon.ico (
    python scripts\make_icon.py
    if errorlevel 1 (
        echo 图标生成失败
        exit /b 1
    )
) else (
    echo 图标已存在，跳过
)

echo.
echo [2/3] 安装依赖...
REM 系统已安装 Pillow 与 pyinstaller；pystray 可能需要补装
python -m pip install --user pystray Pillow pyinstaller 2>nul

echo.
echo [3/3] PyInstaller 打包（onefile + windowed）...
pyinstaller --noconfirm --onefile --windowed ^
    --name "重要事项提醒系统" ^
    --icon assets\icon.ico ^
    --paths _vendor ^
    --hidden-import pystray._win32 ^
    main.py

if errorlevel 1 (
    echo.
    echo 打包失败！
    exit /b 1
)

echo.
echo =============================================================
echo  打包成功！产物：dist\重要事项提醒系统.exe
echo =============================================================
endlocal
