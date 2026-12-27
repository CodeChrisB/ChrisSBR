@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
cd /d %~dp0
cl /nologo /std:c++20 /O2 /MT /EHsc /W4 test.cpp /Fe:test.exe && .\test.exe || exit /b 1
cl /nologo /std:c++20 /O2 /MT /EHsc /W4 /LD kriss_store.cpp /Fe:kriss_store.asi /link /DLL
del *.obj *.exp *.lib test.exe
