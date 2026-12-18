@echo off
cd /d "%~dp0"
if not exist out mkdir out
javac -encoding UTF-8 -d out AdminPage\*.java LoginPage\*.java TAUI\*.java
if errorlevel 1 exit /b 1
java -cp out LoginPage.LoginMain
