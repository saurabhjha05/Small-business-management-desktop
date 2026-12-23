@echo off
setlocal
cd /d "%~dp0"
if not exist "runtime\python.exe" (
 echo Please extract the whole Windows photo package first.
 pause
 exit /b 1
)
runtime\python.exe shop.py --photos
if errorlevel 1 pause
