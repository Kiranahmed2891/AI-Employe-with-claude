@echo off
title Odoo 17 — Start
color 0A

echo.
echo ============================================================
echo   Starting Odoo 17 Community + PostgreSQL 15
echo ============================================================
echo.

cd /d D:\Digital_FTE_FINALE\odoo

echo Pulling latest images (first run only)...
docker-compose pull

echo.
echo Starting containers...
docker-compose up -d

echo.
echo Waiting 30 seconds for Odoo to initialise...
timeout /t 30 /nobreak

echo.
echo Opening Odoo in browser...
start http://localhost:8069

echo.
echo ============================================================
echo   Odoo is starting at: http://localhost:8069
echo.
echo   First time? Go to: http://localhost:8069/web/database/manager
echo   Master Password:    admin123
echo ============================================================
echo.
pause
