@echo off
title Odoo 17 — Stop
color 0C

echo.
echo ============================================================
echo   Stopping Odoo 17 containers
echo ============================================================
echo.

cd /d D:\Digital_FTE_FINALE\odoo

docker-compose stop

echo.
echo Containers stopped. Data is preserved in Docker volumes.
echo Run odoo_setup.bat to start again.
echo.
pause
