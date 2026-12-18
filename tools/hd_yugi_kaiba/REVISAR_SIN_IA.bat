@echo off
chcp 65001 >nul
title Revisar las imagenes que quedaron sin IA
if "%~1"=="" (
  echo Arrastra el mismo Data.dat encima de este archivo.
  pause
  exit /b
)
set "ESRGAN=E:\Descargas\Tools\realesrgan-ncnn-vulkan-20220424-windows\realesrgan-ncnn-vulkan.exe"
set "SALIDA=%~dp1interfaz_hd"
py "%~dp0joey_upscale_ui.py" "%~1" "%SALIDA%" --exe "%ESRGAN%" --lista "%SALIDA%\sin_ia.txt" --rehacer --relleno 256 --tile 32 --lote 1 --debug > "%SALIDA%\revision_sin_ia.txt" 2>&1
echo Listo. Mandame el archivo:
echo %SALIDA%\revision_sin_ia.txt
pause
