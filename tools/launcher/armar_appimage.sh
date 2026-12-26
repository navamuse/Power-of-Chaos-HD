#!/usr/bin/env bash
# Mete el launcher de Linux ya compilado (carpeta "Power of Chaos HD (exe)") en un solo archivo .AppImage.
# Uso: armar_appimage.sh <carpeta del launcher> <salida.AppImage>      No lleva nada de los juegos originales.
set -euo pipefail
ORIGEN="$(cd "$1" && pwd)"
SALIDA="$2"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
G=https://github.com/AppImage
bajar() { curl -fsSL -o "$2" "$1"; echo "$3  $2" | sha256sum -c --quiet; }
bajar "$G/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage" "$TMP/appimagetool" ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0
bajar "$G/type2-runtime/releases/download/20251108/runtime-x86_64" "$TMP/runtime" 2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d
chmod +x "$TMP/appimagetool"
D="$TMP/AppDir"
mkdir -p "$D"
cp -a "$ORIGEN" "$D/launcher"
find "$D/launcher" -name "launcher_ventana.json" -o -name "launcher_error.txt" -o -name "__pycache__" | xargs -r -d '\n' rm -rf
if find "$D" \( -iname "*.dat" -o -iname "*.ydc" -o -iname "Yugi*.exe" -o -iname "Kaiba*.exe" -o -iname "Joey_Pc.exe" \) | grep -v "^$D/launcher/_internal/" | grep .; then
  echo "hay archivos de los juegos: no se arma"; exit 1
fi
cp "$ORIGEN/icono.png" "$D/power-of-chaos-hd.png"
ln -s power-of-chaos-hd.png "$D/.DirIcon"
cat > "$D/power-of-chaos-hd.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Power of Chaos HD Launcher
Comment=Builds and plays Power of Chaos in HD from your own copies of the games
Exec=AppRun
Icon=power-of-chaos-hd
Categories=Game;CardGame;
Terminal=false
EOF
cat > "$D/AppRun" <<'EOF'
#!/bin/sh
exec "${APPDIR:-$(dirname "$(readlink -f "$0")")}/launcher/Power of Chaos HD Launcher" "$@"
EOF
chmod 755 "$D/AppRun"
rm -f "$SALIDA"
ARCH=x86_64 "$TMP/appimagetool" --appimage-extract-and-run --no-appstream --runtime-file "$TMP/runtime" "$D" "$SALIDA"
chmod 755 "$SALIDA"
# Arranca de verdad: el launcher de dentro ejecuta un script y encuentra sus piezas.
cat > "$TMP/dentro.py" <<'EOF'
import os, sys, cv2, tkinter
a = os.path.dirname(sys.executable)
assert os.path.isfile(os.path.join(a, "juego", "JoeyPassionHD.x86_64")) and os.path.isfile(os.path.join(a, "poc_convert.py")), a
assert os.environ.get("APPDIR") and a.startswith(os.environ["APPDIR"]), a
open(sys.argv[1], "w").write("ok")
EOF
"$SALIDA" --appimage-extract-and-run --run-script "$TMP/dentro.py" "$TMP/bien"
[ "$(cat "$TMP/bien")" = ok ]
echo "Listo: $SALIDA ($(($(stat -c %s "$SALIDA") >> 20)) MB)"
