@echo off
chcp 65001 >nul
set R_LIBS_USER=D:\R\library
cd /d "%~dp0"
"D:\R\R-4.6.2\bin\Rscript.exe" "lab5.R"
if errorlevel 1 (
  echo.
  echo Ошибка выполнения. Проверьте, что R установлен в D:\R\R-4.6.2
) else (
  echo.
  echo Готово: результаты в папке results
)
pause
