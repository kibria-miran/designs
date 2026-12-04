@echo off
py -c "import pygame" 2>nul
if errorlevel 1 (
    echo pygame not found, installing...
    py -m pip install -r requirements.txt
    if errorlevel 1 exit /b 1
)
py aladdin.py
