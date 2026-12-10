@echo off
cd /d "%~dp0"
where pyw >nul 2>nul && (start "" pyw app.py & exit /b)
where pythonw >nul 2>nul && (start "" pythonw app.py & exit /b)
echo Python n'est pas installe. Telechargez-le sur https://www.python.org/downloads/
echo (cochez "Add python.exe to PATH" pendant l'installation), puis relancez ce fichier.
pause
