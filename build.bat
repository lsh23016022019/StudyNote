@echo off
cd /d D:\WorkBuddy\StudyNote

echo ========================================
echo   StudyNote - PyInstaller Build
echo ========================================

pyinstaller --noconfirm --onefile --windowed ^
  --name "StudyNote" ^
  --add-data "assets/style.qss;assets" ^
  --hidden-import mss ^
  --hidden-import PyQt5.sip ^
  --hidden-import PyQt5.QtGui ^
  --hidden-import PIL ^
  --hidden-import PIL.Image ^
  --hidden-import sqlite3 ^
  --exclude-module tkinter ^
  --exclude-module matplotlib ^
  --exclude-module numpy ^
  --exclude-module pandas ^
  --clean ^
  main.py

echo.
echo Build complete. Output: dist\StudyNote.exe
pause
