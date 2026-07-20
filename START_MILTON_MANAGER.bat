@echo off
echo Milton Manager OCR AUTO BALANCE FIX 4
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "TESSDATA_PREFIX="
set "TESSERACT_CMD="
title Milton Manager OCR AUTO FIX 4 CLEAN
echo Milton Manager OCR AUTO FIX 4 CLEAN
if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  py -3 -m venv .venv 2>nul || python -m venv .venv
  if errorlevel 1 goto :error
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto :error
)
".venv\Scripts\python.exe" main.py
if errorlevel 1 pause
exit /b 0
:error
echo Failed to prepare Milton Manager.
pause
exit /b 1
