@echo off
rem Run the CDN simulation model; results are written to the results folder.
chcp 65001 >nul
if not exist cdn-sim.jar call build.bat
java -Dfile.encoding=UTF-8 -Dstdout.encoding=UTF-8 -jar cdn-sim.jar
