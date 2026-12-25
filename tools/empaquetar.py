#!/usr/bin/env python3
"""Arma el paquete 'Joey The Passion HD' = launcher + juego exportado de Godot (sin nada del original).

  py tools/empaquetar.py --godot "C:\\ruta\\Godot.exe"            (exporta el .exe con las plantillas instaladas)
  py tools/empaquetar.py --godot ... --solo-pck                      (solo el .pck; sirve para comprobar sin plantillas)

Resultado: dist/Joey The Passion HD/ (+ .zip) con
  ABRIR_LAUNCHER.bat, launcher.py y sus scripts, joey.png, fuentes/ (solo las que el launcher copia al jugador)
  juego/JoeyPassionHD.exe + .pck   -> el launcher lo copia a la carpeta de instalacion
Antes de empaquetar comprueba que el .pck NO trae cartas.json ni las fuentes de Yu-Gi-Oh!."""
import argparse
import os
import shutil
import subprocess
import sys
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROHIBIDO = [b"data/cartas.json", b"Yu-Gi-Oh! ITC", b"Yu-Gi-Oh! Matrix", b"Stone Serif", b"PoC Data/resources", b"joey_image.bin"]
NOMBRE = "Power of Chaos HD"


def pck_limpio(pck):
    datos = open(pck, "rb").read()
    malos = [p.decode() for p in PROHIBIDO if p in datos]
    return malos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--godot", default=os.environ.get("GODOT", ""))
    ap.add_argument("--salida", default=os.path.join(RAIZ, "dist"))
    ap.add_argument("--solo-pck", action="store_true")
    ap.add_argument("--personal", action="store_true",
                    help="incluye las fuentes de Yu-Gi-Oh! y joey.png (SOLO para uso propio; el paquete normal no las lleva)")
    ap.add_argument("--linux", action="store_true", help="exporta el juego para Linux (x86_64) en vez de Windows")
    a = ap.parse_args()
    if not a.godot or not os.path.exists(a.godot):
        sys.exit("Indica el Godot con --godot (o la variable GODOT)")
    # Godot no debe indexar lo generado (si no, mete las fuentes de dist/ y tools/ en el .pck)
    for carpeta in (a.salida, os.path.join(RAIZ, "build"), os.path.join(RAIZ, "tools", "launcher")):
        os.makedirs(carpeta, exist_ok=True)
        open(os.path.join(carpeta, ".gdignore"), "a").close()
    build = os.path.join(RAIZ, "build", "juego")
    shutil.rmtree(build, ignore_errors=True)
    os.makedirs(build)
    exe = os.path.join(build, "JoeyPassionHD" + (".x86_64" if a.linux else ".exe"))
    preset = "Linux Desktop" if a.linux else "Windows Desktop"
    pck = os.path.join(build, "JoeyPassionHD.pck")
    if a.solo_pck:
        cmd = [a.godot, "--headless", "--path", RAIZ, "--export-pack", preset, pck]
    else:
        cmd = [a.godot, "--headless", "--path", RAIZ, "--export-release", preset, exe]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print((r.stdout + r.stderr).strip()[-800:])
    if not os.path.exists(pck):
        sys.exit("No se genero el .pck (¿faltan las plantillas de exportacion en Godot?)")
    malos = pck_limpio(pck)
    if malos:
        sys.exit("El juego trae material que no debe viajar: " + ", ".join(malos))
    print("OK: el .pck no trae cartas.json ni fuentes del juego (%d KB)" % (os.path.getsize(pck) >> 10))
    if a.solo_pck:
        return
    dest = os.path.join(a.salida, NOMBRE)
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(os.path.join(dest, "juego"))
    L = os.path.join(RAIZ, "tools", "launcher")
    for raiz, dirs, fs in os.walk(L):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in fs:
            if f in ("launcher_ventana.json", "resultado_prueba.txt", "launcher_error.txt", ".gdignore") or f.endswith((".pyc", ".import")):
                continue
            licenciado = (os.path.basename(raiz) == "fuentes" and f != "Inter-Bold.otf") or f == "joey.png"
            if licenciado and not a.personal:
                continue
            s = os.path.join(raiz, f)
            d = os.path.join(dest, os.path.relpath(s, L))
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copyfile(s, d)
    for f in os.listdir(build):
        shutil.copyfile(os.path.join(build, f), os.path.join(dest, "juego", f))
    apk = os.path.join(RAIZ, "build", "android", "PowerOfChaosHD.apk")   # opcional: tools/armar_apk_base.sh
    if os.path.isfile(apk):
        os.makedirs(os.path.join(dest, "android"))
        shutil.copyfile(apk, os.path.join(dest, "android", "PowerOfChaosHD.apk"))
    with open(os.path.join(dest, "LEEME.txt"), "w", encoding="utf-8") as fh:
        sys.path.insert(0, L)
        from construir_exe import leeme
        fh.write(leeme(a.linux).replace("Launcher.exe'", "Launcher.exe' (o ABRIR_LAUNCHER.bat con Python 3)"))
    zp = os.path.join(a.salida, NOMBRE + (" (personal)" if a.personal else "") + ".zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for raiz, _, fs in os.walk(dest):
            for f in fs:
                p = os.path.join(raiz, f)
                z.write(p, os.path.join(NOMBRE, os.path.relpath(p, dest)))
    print("Paquete:", zp)


if __name__ == "__main__":
    main()
