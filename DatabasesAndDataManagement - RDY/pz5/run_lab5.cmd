@echo off
setlocal
set "R_LIBS_USER=D:\R\library"
cd /d "%~dp0"
"D:\R\R-4.6.2\bin\Rscript.exe" "lab5.R"
if errorlevel 1 goto fail
echo.
echo Done. All results are in the "results" folder.
goto end
:fail
echo.
echo ERROR: Rscript failed. Check that R is installed in D:\R\R-4.6.2
:end
pause
