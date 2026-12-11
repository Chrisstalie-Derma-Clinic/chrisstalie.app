@echo off
REM Build FingerprintDownloader.exe (jalankan di Windows, butuh Python 3.9+ terinstall)
cd /d "%~dp0"

python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

pyinstaller --noconfirm --onefile --windowed --name FingerprintDownloader fingerprint_downloader.py

echo.
echo Selesai. File exe ada di: %~dp0dist\FingerprintDownloader.exe
pause
