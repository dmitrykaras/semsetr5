@echo off
rem Build the CDN simulation model (requires JDK 21 or newer).
if not exist out mkdir out
javac -encoding UTF-8 -d out src\ru\pgups\cdn\*.java
if errorlevel 1 exit /b 1
jar --create --file cdn-sim.jar --main-class ru.pgups.cdn.Main -C out .
echo Build OK: cdn-sim.jar
