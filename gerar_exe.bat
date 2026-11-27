@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto fail
".venv\Scripts\python.exe" -m pip install "pyinstaller>=6.11,<7"
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --onefile --name RenowlessFPSBooster --hidden-import=pynvml --icon assets\renowless.ico --add-data "assets\renowless.ico;assets" main.py
if errorlevel 1 goto fail
echo EXE: dist\RenowlessFPSBooster.exe
pause
exit /b 0
:fail
echo Falha. Execute instalar.bat primeiro e verifique os erros acima.
pause
exit /b 1
