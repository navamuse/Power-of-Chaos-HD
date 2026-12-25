#!/usr/bin/env bash
# App de Android SIN juegos (build/android/PowerOfChaosHD.apk). El launcher la lleva dentro, le mete los juegos del
# jugador y la firma con la llave de su PC, asi que aqui basta una llave de usar y tirar: esta firma se descarta.
# Uso: tools/armar_apk_base.sh <godot>   (necesita Java 17+, ANDROID_HOME y las plantillas de Android de Godot)
set -euo pipefail
GODOT="$1"
cd "$(dirname "$0")/.."
SDK="${ANDROID_HOME:?falta ANDROID_HOME}"
JAVA="${JAVA_HOME:-$(dirname "$(dirname "$(readlink -f "$(command -v java)")")")}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
keytool -genkeypair -keystore "$TMP/base.keystore" -storepass provisional -keypass provisional -alias base \
  -keyalg RSA -keysize 2048 -validity 365 -dname "CN=base" 2>/dev/null
# Ajustes del editor en una carpeta aparte: no toca los de quien lo ejecute.
export XDG_CONFIG_HOME="$TMP/config"
mkdir -p "$XDG_CONFIG_HOME/godot" build/android
cat > "$XDG_CONFIG_HOME/godot/editor_settings-4.7.tres" <<EOF
[gd_resource type="EditorSettings" format=3]

[resource]
export/android/java_sdk_path = "$JAVA"
export/android/android_sdk_path = "$SDK"
export/android/debug_keystore = "$TMP/base.keystore"
export/android/debug_keystore_user = "base"
export/android/debug_keystore_pass = "provisional"
EOF
export GODOT_ANDROID_KEYSTORE_RELEASE_PATH="$TMP/base.keystore"
export GODOT_ANDROID_KEYSTORE_RELEASE_USER=base GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD=provisional
OUT=build/android/PowerOfChaosHD.apk
rm -f "$OUT"
timeout 900 "$GODOT" --headless --path . --export-release "Android HD" "$OUT" 2>&1 | grep -E "ERROR|error:" || true
[ -s "$OUT" ] || { echo "no se creo $OUT"; exit 1; }
# Debe servirle al launcher y no llevar nada de los juegos.
python3 - "$OUT" <<'PY'
import os, sys, zipfile
z = zipfile.ZipFile(sys.argv[1]); n = z.namelist()
assert "AndroidManifest.xml" in n and "lib/arm64-v8a/libgodot_android.so" in n and "assets/project.binary" in n, "APK incompleto"
malos = [x for x in n if x.lower().endswith((".pck", ".dat", ".keystore", ".ydc", ".wav")) or x.startswith("assets/data/")]
assert not malos, malos
sys.path.insert(0, "tools/launcher")
import launcher
d = sys.argv[1] + ".prueba"
launcher.apk_completo(sys.argv[1], None, d + ".apk", d + ".json")
print("APK base:", os.path.getsize(sys.argv[1]) >> 20, "MB,", len(n), "archivos")
PY
"$(ls -d "$SDK"/build-tools/*/ | sort -V | tail -1)apksigner" verify --verbose "$OUT.prueba.apk" | grep -E "^Verifies|v2 scheme"
rm -f "$OUT".prueba* "$OUT.idsig"
