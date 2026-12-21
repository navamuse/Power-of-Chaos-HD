#!/usr/bin/env python3
"""Convierte el launcher en un .exe (no hace falta Python en el PC del jugador). SE EJECUTA EN WINDOWS:

  py construir_exe.py   (dentro de la carpeta "Power of Chaos HD" descomprimida)  o  py tools\\construir_exe.py (en el proyecto, tras empaquetar.py)

1) instala pyinstaller, pillow, numpy y opencv-python (una vez),
2) compila "Power of Chaos HD Launcher.exe" (carpeta, sin consola),
3) arma "Power of Chaos HD (exe)/" = launcher .exe + scripts de las etapas + juego/ + fuentes/ + fuentes_libres/ + LEEME,
4) crea el .zip para repartir.
Cada etapa del launcher se ejecuta llamando al propio .exe (--run-script), por eso los .py viajan al lado del .exe."""
import argparse
import os
import shutil
import subprocess
import sys
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(os.path.join(AQUI, "launcher.py")) and os.path.isdir(os.path.join(AQUI, "juego")):
    # modo paquete: este script esta dentro de la carpeta 'Power of Chaos HD' ya descomprimida (no hace falta Godot ni el proyecto)
    BASE = AQUI
    L = AQUI
    RAIZ = AQUI
    SALIDA = os.path.join(os.path.dirname(AQUI), "Power of Chaos HD (exe)")
    TRABAJO = os.path.join(AQUI, "_build_exe")
else:
    RAIZ = os.path.dirname(os.path.dirname(AQUI))
    L = os.path.join(RAIZ, "tools", "launcher")
    BASE = os.path.join(RAIZ, "dist", "Power of Chaos HD")          # lo que deja empaquetar.py
    SALIDA = os.path.join(RAIZ, "dist", "Power of Chaos HD (exe)")
    TRABAJO = os.path.join(RAIZ, "build", "exe")
OCULTOS = ["PIL.Image", "PIL.ImageDraw", "PIL.ImageFont", "PIL.ImageOps", "PIL.ImageFilter", "numpy", "cv2",
           "csv", "struct", "hashlib", "argparse", "tkinter", "tkinter.ttk", "tkinter.filedialog",
           "pefile", "zlib", "tempfile", "re", "json", "queue", "threading", "urllib.request", "zipfile"]
SCRIPTS = ["fix_manual.py", "generar_clasicas.py", "joey_cartas_json.py", "joey_cartas_lote.py", "joey_cartas_texto.py",
           "joey_extract.py", "joey_glosario.py", "joey_hd_faltantes.py", "joey_upscale.py", "joey_upscale_fondos.py",
           "joey_upscale_ui.py", "joey_yga.py", "poc_convert.py", "fix_green.py"]
CARPETAS = ["xbrz", "pocextract"]   # Joey HD: extractor del port de Shinigamy19 (MIT), viaja junto al .exe


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-pyinstaller", action="store_true", help="solo arma la carpeta (para revisar rutas); no compila")
    a = ap.parse_args()
    if not os.path.isdir(os.path.join(BASE, "juego")):
        sys.exit("Falta la carpeta del paquete (%s). Corre antes tools\\empaquetar.py o ejecuta este script dentro de 'Power of Chaos HD'." % BASE)
    trabajo = TRABAJO
    shutil.rmtree(trabajo, ignore_errors=True)
    os.makedirs(trabajo)
    carpeta_exe = os.path.join(trabajo, "dist", "Power of Chaos HD Launcher")
    if a.sin_pyinstaller:
        os.makedirs(carpeta_exe)
        open(os.path.join(carpeta_exe, "Power of Chaos HD Launcher.exe"), "wb").write(b"")
    else:
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "pyinstaller", "pillow", "numpy", "opencv-python", "pefile"])
        if r.returncode != 0:
            sys.exit("No se pudieron instalar los paquetes")
        cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--noconsole", "--name", "Power of Chaos HD Launcher",
               "--distpath", os.path.join(trabajo, "dist"), "--workpath", os.path.join(trabajo, "work"),
               "--specpath", trabajo, "--collect-submodules", "PIL"]
        for ico in (os.path.join(RAIZ, "icono_exe.ico"), os.path.join(BASE, "icono_exe.ico")):
            if os.path.exists(ico):
                cmd += ["--icon", ico]
                break
        for m in OCULTOS:
            cmd += ["--hidden-import", m]
        cmd.append(os.path.join(BASE, "launcher.py"))
        r = subprocess.run(cmd)
        if r.returncode != 0 or not os.path.exists(os.path.join(carpeta_exe, "Power of Chaos HD Launcher.exe")):
            sys.exit("PyInstaller no genero Power of Chaos HD Launcher.exe")
    shutil.rmtree(SALIDA, ignore_errors=True)
    shutil.copytree(carpeta_exe, SALIDA)
    shutil.rmtree(trabajo, ignore_errors=True)
    for d in CARPETAS:
        if os.path.isdir(os.path.join(BASE, d)):
            shutil.copytree(os.path.join(BASE, d), os.path.join(SALIDA, d), ignore=shutil.ignore_patterns("__pycache__"))
    for f in SCRIPTS + ["icono.png", "LICENSE_Shinigamy19_MIT.txt"]:
        s = os.path.join(BASE, f)
        if os.path.exists(s):
            shutil.copyfile(s, os.path.join(SALIDA, f))
    shutil.copytree(os.path.join(BASE, "juego"), os.path.join(SALIDA, "juego"))
    shutil.copytree(os.path.join(BASE, "fuentes"), os.path.join(SALIDA, "fuentes"),
                    ignore=shutil.ignore_patterns("Yu-Gi-Oh*", "Stone Serif*", "*.import"))   # las TCG nunca viajan
    if os.path.isdir(os.path.join(BASE, "fuentes_libres")):
        shutil.copytree(os.path.join(BASE, "fuentes_libres"), os.path.join(SALIDA, "fuentes_libres"))
    with open(os.path.join(SALIDA, "LEEME.txt"), "w", encoding="utf-8") as fh:
        fh.write("POWER OF CHAOS HD - BETA 0.4 (Yugi the Destiny, Kaiba the Revenge y Joey the Passion)\n"
                 "Juego completo del port de Shinigamy19 (MIT, ver LICENSE_Shinigamy19_MIT.txt) con graficos HD, lupa (Z), pausa (P en el duelo) y opciones (MAS OPCIONES en el titulo o F10).\n"
                 "Hecho con ayuda de IA.\n\n"
                 "1. Pon tus juegos originales en una carpeta (cada uno en su subcarpeta, con su exe, Data.dat y Voice.dat).\n"
                 "2. Abre 'Power of Chaos HD Launcher.exe' (no necesita Python). Si Windows avisa de 'editor desconocido', pulsa 'Mas informacion' y 'Ejecutar de todos modos'.\n"
                 "3. Elige la carpeta de los juegos y donde instalar, y pulsa INSTALAR (con los 3 juegos tarda varias horas).\n"
                 "4. Al terminar queda Power of Chaos HD.exe: abre el selector de Yugi, Kaiba y Joey.\n"
                 "Fuentes de las cartas: viene Crimson Text (libre, SIL OFL 1.1). Si tienes las fuentes TCG de Yu-Gi-Oh! (no se distribuyen), copialas en la carpeta 'fuentes'.\n"
                 "No incluye material de Konami: todo sale de TUS juegos.\n")
    zp = SALIDA + ".zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for raiz, _, fs in os.walk(SALIDA):
            for f in fs:
                p = os.path.join(raiz, f)
                z.write(p, os.path.join("Power of Chaos HD", os.path.relpath(p, SALIDA)))
    print("Listo:", zp)


if __name__ == "__main__":
    main()
