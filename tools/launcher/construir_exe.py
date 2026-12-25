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
import tarfile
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
WIN = sys.platform == "win32"
EXE = "Power of Chaos HD Launcher" + (".exe" if WIN else "")   # Linux: el mismo launcher sin extension
OCULTOS = ["PIL.Image", "PIL.ImageDraw", "PIL.ImageFont", "PIL.ImageOps", "PIL.ImageFilter", "numpy", "cv2",
           "csv", "struct", "hashlib", "argparse", "tkinter", "tkinter.ttk", "tkinter.filedialog",
           "pefile", "zlib", "tempfile", "re", "json", "queue", "threading", "urllib.request", "zipfile"]
SCRIPTS = ["fix_manual.py", "generar_clasicas.py", "joey_cartas_json.py", "joey_cartas_lote.py", "joey_cartas_texto.py",
           "joey_extract.py", "joey_glosario.py", "joey_hd_faltantes.py", "joey_upscale.py", "joey_upscale_fondos.py",
           "joey_upscale_ui.py", "joey_yga.py", "poc_convert.py", "fix_green.py"]
CARPETAS = ["xbrz", "pocextract"]   # Joey HD: extractor del port de Shinigamy19 (MIT), viaja junto al .exe


def leeme(linux=False):
    launcher = "Power of Chaos HD Launcher" + ("" if linux else ".exe")
    juego = "Power of Chaos HD" + (".x86_64" if linux else ".exe")
    aviso_es = "" if linux else " Si Windows avisa de 'editor desconocido', pulsa 'Mas informacion' y 'Ejecutar de todos modos'."
    aviso_en = "" if linux else " If Windows warns about an unknown publisher, click 'More info' and 'Run anyway'."
    if linux:
        aviso_es = " Necesita una tarjeta grafica con drivers Vulkan para pasar las imagenes a HD."
        aviso_en = " HD upscaling needs a graphics card with Vulkan drivers."
    return ("POWER OF CHAOS HD - BETA 0.5.2 (Yugi the Destiny, Kaiba the Revenge, Joey the Passion)\n\n"
            "ESPANOL\n"
            "Port de Shinigamy19 (MIT, ver LICENSE_Shinigamy19_MIT.txt) con graficos HD, lupa (Z), pausa (P en el duelo) y MAS OPCIONES (boton en el titulo). Hecho con ayuda de IA.\n"
            "1. Pon tus juegos originales en una carpeta (cada uno en su subcarpeta, con su exe, Data.dat y Voice.dat).\n"
            "2. Abre '" + launcher + "'." + aviso_es + "\n"
            "3. Elige la carpeta de los juegos y donde instalar, y pulsa INSTALAR (con los 3 juegos, cerca de una hora con una RTX 2060 y ~9 GB).\n"
            "4. Juega con '" + juego + "' en la carpeta de instalacion.\n"
            "Si ya tenias una version anterior: cierra el juego, elige la misma carpeta de instalacion y pulsa ACTUALIZAR. Tus partidas se conservan.\n"
            "Android: pulsa CREAR PARA ANDROID y elige SI (si falta instalar los juegos, lo hace primero): sale un APK con tus juegos dentro, en la carpeta 'Para el telefono'. Es solo para ti, no lo compartas.\n"
            "No incluye material de Konami: todo sale de TUS juegos. Fuente de las cartas: Crimson Text (SIL OFL 1.1).\n\n"
            "ENGLISH\n"
            "Shinigamy19's port (MIT) with HD graphics, magnifier (Z), pause (P in duels) and MORE OPTIONS (button on the title screen). Made with the help of AI.\n"
            "1. Put your original games in one folder (each in its own subfolder, with its exe, Data.dat and Voice.dat).\n"
            "2. Run '" + launcher + "'." + aviso_en + "\n"
            "3. Choose the games folder and where to install, and press INSTALL (all 3 games: about an hour on an RTX 2060, ~9 GB).\n"
            "4. Play with '" + juego + "' in the install folder.\n"
            "If you had an older version: close the game, choose the same install folder and press UPDATE. Your saves are kept.\n"
            "Android: press CREATE FOR ANDROID and choose YES (it installs the games first if needed): you get one APK with your games inside, in the 'Para el telefono' folder. It is for you only, do not share it.\n"
            "Nothing from Konami is included: everything is built from YOUR games. Card font: Crimson Text (SIL OFL 1.1).\n")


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
        open(os.path.join(carpeta_exe, EXE), "wb").write(b"")
    else:
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "pyinstaller", "pillow", "numpy", "opencv-python-headless", "pefile"])
        if r.returncode != 0:
            sys.exit("No se pudieron instalar los paquetes")
        cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--noconsole", "--name", "Power of Chaos HD Launcher",
               "--distpath", os.path.join(trabajo, "dist"), "--workpath", os.path.join(trabajo, "work"),
               "--specpath", trabajo, "--collect-submodules", "PIL"]
        for ico in (os.path.join(RAIZ, "icono_exe.ico"), os.path.join(BASE, "icono_exe.ico")):
            if WIN and os.path.exists(ico):
                cmd += ["--icon", ico]
                break
        for m in OCULTOS:
            cmd += ["--hidden-import", m]
        cmd.append(os.path.join(BASE, "launcher.py"))
        r = subprocess.run(cmd)
        if r.returncode != 0 or not os.path.exists(os.path.join(carpeta_exe, EXE)):
            sys.exit("PyInstaller no genero " + EXE)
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
    if os.path.isdir(os.path.join(BASE, "android")):   # APK sin datos de los juegos
        shutil.copytree(os.path.join(BASE, "android"), os.path.join(SALIDA, "android"))
    shutil.copytree(os.path.join(BASE, "fuentes"), os.path.join(SALIDA, "fuentes"),
                    ignore=shutil.ignore_patterns("Yu-Gi-Oh*", "Stone Serif*", "*.import"))   # las TCG nunca viajan
    if os.path.isdir(os.path.join(BASE, "fuentes_libres")):
        shutil.copytree(os.path.join(BASE, "fuentes_libres"), os.path.join(SALIDA, "fuentes_libres"))
    with open(os.path.join(SALIDA, "LEEME.txt"), "w", encoding="utf-8") as fh:
        fh.write(leeme(not WIN))
    if not WIN:
        for f in (os.path.join(SALIDA, EXE), os.path.join(SALIDA, "xbrz", "xbrz_cli"), os.path.join(SALIDA, "juego", "JoeyPassionHD.x86_64")):
            os.chmod(f, 0o755)
        tp = SALIDA + ".tar.gz"      # conserva los permisos de ejecucion
        with tarfile.open(tp, "w:gz") as t:
            t.add(SALIDA, "Power of Chaos HD")
        print("Listo:", tp)
        return
    zp = SALIDA + ".zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for raiz, _, fs in os.walk(SALIDA):
            for f in fs:
                p = os.path.join(raiz, f)
                z.write(p, os.path.join("Power of Chaos HD", os.path.relpath(p, SALIDA)))
    print("Listo:", zp)


if __name__ == "__main__":
    main()
