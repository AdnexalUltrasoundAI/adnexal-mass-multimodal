@echo off
setlocal
pushd "%~dp0" || exit /b 1
echo Close the previous output workbook before running.
python -c "import sys; sys.exit(sys.version_info.major != 3)" >nul 2>nul
if errorlevel 1 goto launcher
python run_study.py
goto check
:launcher
py -3 -c "import sys" >nul 2>nul
if errorlevel 1 goto missing
py -3 run_study.py
:check
if errorlevel 1 goto failed
echo Completed. Open results\reader_study_results.xlsx
start "" "results"
popd
pause
exit /b 0
:missing
echo Python not found. In VS Code select your interpreter and run run_study.py.
:failed
echo Analysis did not finish. Check the message above.
popd
pause
exit /b 1
