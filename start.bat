@echo off
title Indian Tax Advisor Launcher
echo =====================================================
echo Bootstrapping Indian Tax Advisor Web Application...
echo =====================================================

:: Copy environment file if missing
if not exist "backend\.env" (
    echo [Config] Setting up default backend .env file...
    copy "backend\.env.example" "backend\.env"
)

:: Install Python backend dependencies
echo [1/3] Checking and installing Python backend packages...
cd backend
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [Error] Failed to install Python dependencies. Ensure Python is added to PATH.
    pause
    exit /b %errorlevel%
)

:: Install Frontend packages
echo [2/3] Checking and installing React Node packages...
cd ../frontend
call npm install
if %errorlevel% neq 0 (
    echo [Error] Failed to install frontend npm packages. Ensure Node.js and npm are installed.
    pause
    exit /b %errorlevel%
)

:: Launch servers
echo [3/3] Launching servers...
cd ..

:: Start FastAPI backend
start "Tax Advisor - Backend Server" cmd /c "echo Launching FastAPI... & cd backend & uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

:: Start Vite React frontend
start "Tax Advisor - Frontend client" cmd /c "echo Launching Vite React... & cd frontend & npm run dev"

echo =====================================================
echo Launch Successful!
echo - Frontend running at: http://localhost:3000
echo - Backend API running at: http://localhost:8000
echo =====================================================
pause
