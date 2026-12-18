@echo off
chcp 65001 >nul
title Pasar interfaz a HD (Power of Chaos)
if "%~1"=="" (
  echo Arrastra el Data.dat de Yugi o de Kaiba encima de este archivo.
  pause
  exit /b
)
set "ESRGAN=E:\Descargas\Tools\realesrgan-ncnn-vulkan-20220424-windows\realesrgan-ncnn-vulkan.exe"
if not exist "%ESRGAN%" (
  echo No encuentro Real-ESRGAN en:
  echo %ESRGAN%
  echo Abre este .bat con el Bloc de notas y cambia la ruta de la linea ESRGAN.
  pause
  exit /b
)
set "SALIDA=%~dp1interfaz_hd"
echo Juego:  %~1
echo Salida: %SALIDA%
echo.
py "%~dp0joey_upscale_ui.py" "%~1" "%SALIDA%" --exe "%ESRGAN%"
echo.
echo Revisando las que salieron sin IA...
py "%~dp0joey_upscale_ui.py" "%~1" "%SALIDA%" --exe "%ESRGAN%" --detectar
echo.
echo Listo. Las imagenes HD quedaron en %SALIDA%
pause
