@echo off
set R_LIBS=D:/ctwrf_reval/Rlib
set PATH=D:\rtools43\usr\bin;D:\rtools43\x86_64-w64-mingw32.static.posix\bin;%PATH%
"D:\R\R-4.3.3\bin\Rscript.exe" %*
