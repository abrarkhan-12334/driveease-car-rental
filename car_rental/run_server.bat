@echo off
cd /d "%~dp0"
echo ============================================================
echo   DriveEase Car Rental Management System (Django + MySQL)
echo ============================================================
echo Starting development server at http://127.0.0.1:8000/
echo Make sure MySQL (XAMPP or MySQL Server) is running on port 3306.
echo.
if not exist "venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found. Run:
    echo   python -m venv venv
    echo   venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)
venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
pause
