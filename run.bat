@echo off
title ZeitTrack - NFC Zeiterfassung
cd /d "%~dp0"
python main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Error al iniciar la aplicacion con Python.
    pause
)
