@echo off
title FitKal - Akilli Kalori Takibi Baslatiliyor...
color 0A

echo ======================================================
echo          FITKAL PROJESI BASLATILIYOR
echo ======================================================
echo.

set PYLAUNCH=py
py --version >nul 2>&1
if %errorlevel% neq 0 (
    set PYLAUNCH=python
    python --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo [HATA] Python bulunamadi! python.org adresinden kurun.
        pause
        exit /b 1
    )
)

if not exist "venv\Scripts\python.exe" (
    echo [*] Sanal ortam bulunamadi, olusturuluyor...
    %PYLAUNCH% -m venv venv
    if %errorlevel% neq 0 (
        echo [HATA] venv olusturulamadi.
        pause
        exit /b 1
    )
)

set PY=venv\Scripts\python.exe

echo [*] Gerekli kutuphaneler kontrol ediliyor (venv)...
"%PY%" -m pip install --upgrade pip -q
"%PY%" -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [HATA] Kutuphaneler yuklenirken bir sorun olustu.
    pause
    exit /b 1
)

echo [*] SQL Veritabani kontrol ediliyor...
"%PY%" database.py

echo [*] Sunucu baslatiliyor...
start "FitKal Sunucu" "%PY%" app.py

echo [*] Sunucunun hazir olmasi bekleniyor...
timeout /t 5 /nobreak >nul

echo [*] Microsoft Edge aciliyor...
where msedge >nul 2>&1
if %errorlevel% equ 0 (
    start msedge http://127.0.0.1:5000
    goto edge_acildi
)
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" (
    start "" "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" http://127.0.0.1:5000
    goto edge_acildi
)
if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" (
    start "" "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" http://127.0.0.1:5000
    goto edge_acildi
)
echo [UYARI] Edge bulunamadi. Elle ac: http://127.0.0.1:5000
goto edge_bitti
:edge_acildi
echo [OK] Uygulama Microsoft Edge'de acildi.
:edge_bitti

echo Kapatmak icin "FitKal Sunucu" penceresini kapatın.
pause
