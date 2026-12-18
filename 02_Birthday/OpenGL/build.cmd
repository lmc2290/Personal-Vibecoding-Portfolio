@echo off
cd /d "%~dp0"
cl /nologo /EHsc /std:c++17 /utf-8 /O2 *.cpp Scene\*.cpp /Fe:Birthday.exe /link opengl32.lib glu32.lib glut32.lib
