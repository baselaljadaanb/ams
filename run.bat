@echo off
cd /d "%~dp0"
set FLASK_APP=app
set FLASK_DEBUG=1
echo.
echo  ============================
echo   AMS - نظام إدارة الحضور
echo  ============================
echo.
echo  http://127.0.0.1:5000/auth/login/admin
echo  Email: admin@ams.local
echo  Pass:  admin123
echo.
python -m flask run --port=5000
pause
