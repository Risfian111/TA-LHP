@echo off
cd /d "%~dp0"
python START_THERMAL_SIMULATION.py %*
if errorlevel 1 echo Proses berhenti dengan galat. Lihat pesan di atas.
pause
