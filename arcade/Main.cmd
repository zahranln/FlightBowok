@echo off
rem Klik dua kali untuk main mode arcade. Merakit dulu kalau kodenya berubah. Unreal di tempat lain: set UE=E:\UE_4.27
setlocal
if not defined UE set "UE=D:\UE_4.27"
set "P=%~dp0Arcade.uproject"
set "R=%~dp0Content\Python\bahan.py"
set "C=%~dp0Saved\bahan-terpakai.txt"
if not exist "%UE%\Engine\Binaries\Win64\UE4Editor.exe" echo Unreal 4.27 tidak ada di %UE%& pause& exit /b 1
call "%UE%\Engine\Build\BatchFiles\Build.bat" ArcadeEditor Win64 Development -Project="%P%" -WaitMutex
if errorlevel 1 echo Gagal merakit, baca pesan di atas& pause& exit /b 1
fc /b "%R%" "%C%" >nul 2>&1
if not errorlevel 1 if exist "%~dp0Content\Bahan\M_Awan.uasset" goto main
echo Membuat bahan, sekitar satu menit
"%UE%\Engine\Binaries\Win64\UE4Editor-Cmd.exe" "%P%" -run=pythonscript -script="%R%" -unattended -nosplash -nosound
if errorlevel 1 echo Gagal membuat bahan, lihat Saved\Logs& pause& exit /b 1
if not exist "%~dp0Saved" mkdir "%~dp0Saved"
copy /y "%R%" "%C%" >nul
:main
start "" "%UE%\Engine\Binaries\Win64\UE4Editor.exe" "%P%" -game -fullscreen -ResX=1920 -ResY=1080 %*
