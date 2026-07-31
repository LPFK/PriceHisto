@echo off
:: Riftbound daily price fetch + sourcing report
:: Run by Windows Task Scheduler at 21:00 local time (after TCGCSV's ~20:00 UTC build)

set PYTHON=C:\Users\emmab\AppData\Local\Programs\Python\Python313\python.exe
set DIR=C:\PriceHisto
set LOG=%DIR%\logs\fetch.log

:: Ensure log directory exists
if not exist "%DIR%\logs" mkdir "%DIR%\logs"

cd /d "%DIR%"

echo. >> "%LOG%"
echo ============================= >> "%LOG%"
echo %DATE% %TIME% >> "%LOG%"
echo ============================= >> "%LOG%"

echo [fetch] Starting... >> "%LOG%"
"%PYTHON%" fetch_tcgcsv.py >> "%LOG%" 2>&1
if errorlevel 1 (
    echo [fetch] FAILED >> "%LOG%"
    exit /b 1
)

echo [report] Starting... >> "%LOG%"
"%PYTHON%" sourcing_report.py >> "%LOG%" 2>&1
if errorlevel 1 (
    echo [report] FAILED >> "%LOG%"
    exit /b 1
)

echo [done] >> "%LOG%"
