@echo off
rem Convierte el launcher en .exe (sin Python para el jugador). Doble clic en Windows, dentro de la carpeta del paquete.
cd /d "%~dp0"
py -3 construir_exe.py
if errorlevel 1 (
  echo.
  echo Algo fallo. Copia el texto de arriba y mandalo para corregirlo.
  pause
  exit /b 1
)
echo.
echo Listo. Mira la carpeta "Power of Chaos HD (exe)" junto a esta y su .zip: ese .zip es el que se reparte (no necesita Python).
pause
