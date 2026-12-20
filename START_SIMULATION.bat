@echo off
title Smart Motorcycle Telematics Simulation Launcher
echo ============================================================================
echo  CAN-OBD Based Smart Motorcycle Telematics and Predictive Safety System
echo  Theme: Protecting Two-Wheeler Riders and Pedestrians (100%% Software Sim)
echo ============================================================================
echo.

set ROOT_DIR=%~dp0
cd /d "%ROOT_DIR%"

echo [1/3] Starting FastAPI + WebSocket + VirtualBus Backend on http://127.0.0.1:8000 ...
start "Motorcycle Telematics Backend (FastAPI)" cmd /k "cd /d "%ROOT_DIR%" && python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"

timeout /t 3 /nobreak >nul

echo [2/3] Starting React + TypeScript + Vite Frontend on http://localhost:5173 ...
start "Motorcycle Telematics Frontend (Vite)" cmd /k "cd /d "%ROOT_DIR%frontend" && npm.cmd run dev -- --host 127.0.0.1 --port 5173"

timeout /t 4 /nobreak >nul

echo [3/3] Opening http://localhost:5173/ in your default browser ...
start "" "http://localhost:5173/"

echo.
echo Both servers launched. Close the two terminal windows to stop the simulation.
pause
