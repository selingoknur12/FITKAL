@echo off
title FitKal - Sanal Ortam Kurulumu
color 0B

echo ======================================================
echo          FITKAL - VENV KURULUMU
echo ======================================================
echo.

set PYLAUNCH=py
py --version >nul 2>&1
if %errorlevel% neq 0 (
    set PYLAUNCH=python
    python --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo [HATA] Python bulunamadi. Python 3.10+ kurun.
        pause
        exit /b 1
    )
)

if not exist "venv\Scripts\python.exe" (
    echo [*] Sanal ortam olusturuluyor...
    %PYLAUNCH% -m venv venv
    if %errorlevel% neq 0 (
        echo [HATA] venv olusturulamadi.
        pause
        exit /b 1
    )
)

echo [*] Bagimliliklar yukleniyor...
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [HATA] Paket kurulumu basarisiz.
    pause
    exit /b 1
)

echo.
echo [OK] venv hazir. Uygulamayi baslatmak icin FitKal_Baslat.bat kullanin.
pause
