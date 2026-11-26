@echo off
REM build.bat — Nuitka standalone build with UAC elevation manifest.
REM Requires an MSVC Build Tools or MinGW64 C compiler on PATH.

python -m nuitka main.py ^
  --standalone ^
  --enable-plugin=pyside6 ^
  --windows-uac-admin ^
  --windows-console-mode=disable ^
  --windows-icon-from-ico=resources\icons\app.ico ^
  --windows-company-name="ABC_Comp" ^
  --windows-product-name="Win Smart Clean Advance" ^
  --windows-file-version=1.0.0.0 ^
  --windows-product-version=1.0.0.0 ^
  --include-data-dir=resources=resources ^
  --output-dir=dist

echo.
echo Build complete. Output in dist\main.dist\
pause
