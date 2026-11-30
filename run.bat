@echo off
rem Jalankan Duel Scanner. Aplikasi restart sendiri tiap file .py di app\ atau src\ berubah. Berhenti: Ctrl+C
cd /d "%~dp0"
start "" /min cmd /c "timeout /t 6 >nul & start http://localhost:8501"
uv run --with watchfiles watchfiles --filter python "streamlit run app/app.py --server.port 8501 --server.headless true" app src
