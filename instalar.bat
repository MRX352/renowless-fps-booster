@echo off
cd /d "%~dp0"
setlocal
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 py -3 -m venv .venv
    if not exist ".venv\Scripts\python.exe" python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" goto fail
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo Instalacao concluida. Abra abrir.vbs ou gerar_exe.bat.
pause
exit /b 0
:fail
echo Falha. Instale Python 3.12 de 64 bits em python.org e tente novamente.
pause
exit /b 1
