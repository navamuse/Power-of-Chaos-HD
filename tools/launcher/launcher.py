#!/usr/bin/env python3
"""
Launcher de Power of Chaos HD (Yugi the Destiny, Kaiba the Revenge y Joey the Passion en HD sobre el port de
Shinigamy19, MIT). Toma UNA CARPETA CON LOS JUEGOS DEL USUARIO (cada uno con su Data.dat, Voice.dat y exe) y prepara
todo lo que el port necesita, sin distribuir nada de Konami. Crea "Power of Chaos HD.exe" (selector de Yugi, Kaiba y Joey) en la carpeta de
salida; los tres comparten PoC Data (y con ella las cartas desbloqueadas, como el "Common" del original). Trabaja por etapas; cada etapa se puede repetir y se salta si ya esta hecha.

  1 comprobar  verifica los archivos del juego (magia KCEJYUGI, tamanos, hash) y los guarda en importado.json
  2 tablas     extrae las tablas (bin#) y genera cartas.json (nombres, textos en 6 idiomas, ATK/DEF, tipos...)
  3 fuentes    deja las fuentes de las cartas en <salida>/fuentes
  4 cartas_hd  escala las 777 cartas con Real-ESRGAN y rehace el texto -> cartas_hd / cartas_base
  5 clasicas   cartas en formato anime -> cartas_clasicas
  6 interfaz   escala ~2.500 imagenes de la interfaz -> interfaz_hd

Uso:  python launcher.py --juego "E:\\Joey The Passion" --salida "E:\\Joey The Passion\\poc_datos" [--etapas 1,2,3]
Sin argumentos abre una ventana (necesita tkinter).
"""
import argparse
import base64
import hashlib
import json
import os
import secrets
import shutil
import struct
import subprocess
import sys
import threading
import time
import zlib

FROZEN = bool(getattr(sys, "frozen", False))   # .exe de PyInstaller: no hay Python aparte; cada etapa se ejecuta con el propio .exe
AQUI = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
if FROZEN and sys.platform.startswith("linux"):
    # PyInstaller apunta LD_LIBRARY_PATH a sus librerias: los programas externos (Real-CUGAN, xBRZ, el juego)
    # deben usar las del sistema. Solo afecta a los procesos que se abran desde aqui.
    _orig = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    if _orig:
        os.environ["LD_LIBRARY_PATH"] = _orig
    else:
        os.environ.pop("LD_LIBRARY_PATH", None)
if FROZEN and len(sys.argv) > 2 and sys.argv[1] == "--run-script":
    # el launcher se llama a si mismo para ejecutar una etapa (equivale a "python script.py args")
    import runpy
    _sc = sys.argv[2]
    sys.argv = [_sc] + sys.argv[3:]
    sys.path.insert(0, os.path.dirname(_sc))
    runpy.run_path(_sc, run_name="__main__")
    sys.exit(0)
PYCMD = [sys.executable, "--run-script"] if FROZEN else [sys.executable]
MAGIA = b"KCEJYUGI"


def oculta(t):
    """Quita del texto mostrado la carpeta personal del usuario (C:\\Users\\nombre -> ~) para que ni la pantalla, ni el log,
    ni un error pegado en un reporte dejen ver su usuario o su carpeta. Solo cambia lo que se muestra, no las rutas reales."""
    s = str(t)
    h = os.path.expanduser("~")
    for v in {h, h.replace("\\", "/"), os.environ.get("USERPROFILE", ""), os.environ.get("HOME", "")}:
        if v and len(v) > 3:
            i = s.lower().find(v.lower())
            while i >= 0:
                s = s[:i] + "~" + s[i + len(v):]
                i = s.lower().find(v.lower())
    return s
FUENTES = ["Inter-Bold.otf", "Stone Serif Semibold.ttf", "Yu-Gi-Oh! ITC Stone Serif LT Italic.ttf",
           "Yu-Gi-Oh! ITC Stone Serif Small Caps Bold.ttf", "Yu-Gi-Oh! Matrix Book.ttf",
           "Yu-Gi-Oh! Matrix Regular Small Caps 1.ttf", "Yu-Gi-Oh! Matrix Regular Small Caps 2.ttf"]
ETAPAS = {1: "comprobar", 2: "tablas", 3: "fuentes", 4: "cartas_hd", 5: "clasicas", 6: "interfaz", 7: "glosario", 8: "voz",
          9: "port"}


def buscar(carpeta, nombre):
    """Busca un archivo sin importar mayusculas/minusculas."""
    if not os.path.isdir(carpeta):
        return ""
    try:
        archivos = os.listdir(carpeta)
    except OSError:   # carpetas de Windows sin permiso (p. ej. "Configuracion local"): se saltan
        return ""
    for f in archivos:
        if f.lower() == nombre.lower():
            return os.path.join(carpeta, f)
    return ""


JUEGOS = {"yugi": "Yugi_Pc.exe", "kaiba": "Kaiba_Pc.exe", "joey": "Joey_Pc.exe"}
NOMBRE_EXE = {"yugi": "Yugi", "kaiba": "Kaiba", "joey": "Joey"}


def detectar_juegos(carpeta, profundidad=2):
    """{juego: carpeta} de los juegos de Power of Chaos dentro de 'carpeta' (ella misma o subcarpetas): cada uno
    se reconoce por su exe con un Data.dat al lado."""
    halla = {}
    if not carpeta or not os.path.isdir(carpeta):
        return halla
    pend = [(carpeta, 0)]
    while pend:
        d, n = pend.pop(0)
        for juego, exe in JUEGOS.items():
            if juego not in halla and buscar(d, exe) and buscar(d, "Data.dat"):
                halla[juego] = d
        if n < profundidad:
            try:
                subs = sorted(os.path.join(d, x) for x in os.listdir(d) if os.path.isdir(os.path.join(d, x)))
            except OSError:
                subs = []
            pend += [(x, n + 1) for x in subs if os.path.basename(x).lower() not in ("interfaz_hd", "cartas_hd", "poc data")]
    return {j: halla[j] for j in JUEGOS if j in halla}


def sha(path, limite=64 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read(limite))
    return h.hexdigest()[:16]


def _info_juego(c, carpeta, exe_nombre):
    info = {}
    for nm in ["Data.dat", "Voice.dat", "Region.dat", exe_nombre]:
        p = buscar(carpeta, nm)
        if not p:
            if nm == "Data.dat":
                raise RuntimeError("No encuentro Data.dat en " + oculta(carpeta))
            c["log"]("  aviso: falta " + nm)
            continue
        info[nm] = {"ruta": p, "bytes": os.path.getsize(p), "sha256_inicio": sha(p)}
    with open(info["Data.dat"]["ruta"], "rb") as f:
        if f.read(8) != MAGIA:
            raise RuntimeError("Data.dat no tiene la cabecera KCEJYUGI: no es el archivo del juego (%s)." % oculta(carpeta))
    return info


def comprobar_edicion(c, juego, info):
    """El motor de duelos necesita el exe que conocemos. Mejor avisar aqui, en segundos, que tras escalar todo."""
    exe = info.get(JUEGOS[juego])
    if not exe:
        return
    sys.path.insert(0, AQUI)
    import poc_convert
    from pathlib import Path
    try:
        bien = poc_convert.exe_conocido(juego, Path(exe["ruta"]))
    except Exception:
        bien = False
    if bien:
        return
    nombre = "diagnostico_%s.txt" % juego
    try:   # solo nombres, tamanos y huellas: nada del contenido del juego ni rutas del equipo
        import pefile
        from pocextract import dat
        lin = ["Power of Chaos HD - %s" % juego]
        for nm in info:
            lin.append("%s  %d bytes  sha256(64MB) %s" % (nm, info[nm]["bytes"], info[nm]["sha256_inicio"]))
        try:
            pe = pefile.PE(exe["ruta"], fast_load=True)
            lin.append("exe %x" % pe.FILE_HEADER.TimeDateStamp + "".join("  %s:%x:%x" % (x.Name.strip(b"\0").decode("latin1"), x.VirtualAddress, x.SizeOfRawData) for x in pe.sections))
        except Exception as e:
            lin.append("exe: %s" % type(e).__name__)
        lin += [e.name for e in dat.list_entries(info["Data.dat"]["ruta"])]
        with open(os.path.join(c["salida"], nombre), "w", encoding="utf-8") as f:
            f.write("\n".join(lin) + "\n")
    except Exception as e:
        c["log"]("  no pude escribir %s (%s)" % (nombre, type(e).__name__))
    raise RuntimeError("Esta edicion de %s aun no es compatible. Envianos %s, que esta en la carpeta de instalacion / This edition of "
                       "the game is not supported yet: please send us %s from the install folder" % (NOMBRE_EXE[juego], nombre, nombre))


def etapa_comprobar(c):
    juegos = c.get("juegos") or {}
    if not juegos:   # compatibilidad: una sola carpeta de Joey
        juegos = {"joey": c["juego"]}
    c["datos"]["juegos"] = {}
    for juego, carpeta in juegos.items():
        info = _info_juego(c, carpeta, JUEGOS[juego])
        if juego == "joey" and "Joey_Pc.exe" in info:
            info["joey_pc.exe"] = info["Joey_Pc.exe"]
        c["datos"]["juegos"][juego] = info
        c["log"]("  %s: Data.dat correcto (%d MB)" % (NOMBRE_EXE[juego], info["Data.dat"]["bytes"] >> 20))
        comprobar_edicion(c, juego, info)
    # Las cartas y tablas salen del juego con mas cartas: Joey (778) trae todas las de Yugi y Kaiba.
    principal = "joey" if "joey" in juegos else list(juegos)[0]
    c["juego"] = juegos[principal]
    c["datos"]["archivos"] = c["datos"]["juegos"][principal]
    c["datos"]["principal"] = principal


class Cancelado(Exception):
    pass


CANCELAR = threading.Event()   # la ventana lo activa con el boton Cancelar
_FR = lambda f: None            # progreso dentro de la etapa actual (0..1); lo fija ejecutar()


def _contar(carpeta):
    return sum(len(fs) for _, _, fs in os.walk(carpeta))


def _run(args, env=None, contar=None):
    """subprocess.run con captura, cancelable y con progreso opcional.
    contar=(carpeta, total): fraccion = archivos en carpeta / total."""
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, creationflags=(0x08000000 if sys.platform=="win32" else 0))
    while True:
        try:
            out, err = proc.communicate(timeout=1.0)
            break
        except subprocess.TimeoutExpired:
            if CANCELAR.is_set():
                if sys.platform == "win32":   # mata tambien a realesrgan-ncnn-vulkan.exe
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, creationflags=(0x08000000 if sys.platform=="win32" else 0))
                else:
                    proc.kill()
                proc.communicate()
                raise Cancelado()
            if contar and contar[1]:
                try:
                    _FR(min(1.0, _contar(contar[0]) / float(contar[1])))
                except Exception:
                    pass
    return subprocess.CompletedProcess(args, proc.returncode, out, err)


def py(*args, contar=None):
    r = _run(PYCMD + list(args), contar=contar)
    if r.returncode != 0:
        raise RuntimeError((r.stdout + r.stderr).strip()[-600:])
    return r.stdout


def etapa_tablas(c):
    dat = c["datos"]["archivos"]["Data.dat"]["ruta"]
    tmp = os.path.join(c["salida"], "_tmp_tablas")
    os.makedirs(tmp, exist_ok=True)
    py(os.path.join(AQUI, "joey_extract.py"), dat, tmp, "--only", "bin#")
    py(os.path.join(AQUI, "joey_extract.py"), dat, tmp, "--only", "card")   # trae card\\list_card.txt (nombre del BMP de cada carta)
    carpeta = os.path.join(tmp, "bin#")
    if not os.path.isdir(carpeta):
        carpeta = tmp
    lista = ""
    for raiz, _, fs in os.walk(tmp):
        for f in fs:
            if f.lower() == "list_card.txt":
                lista = os.path.join(raiz, f)
    destino = os.path.join(c["salida"], "cartas.json")
    args = [os.path.join(AQUI, "joey_cartas_json.py"), carpeta, destino] + ([lista] if lista else [])
    py(*args)
    cartas = json.load(open(destino, encoding="utf-8"))
    # erratas del propio Data.dat que corregimos a mano (el original trae basura dentro del texto)
    for cd in cartas:
        for lg, t in cd["descripcion"].items():
            if "+E16" in t:
                cd["descripcion"][lg] = t.replace("+E16", "")
    json.dump(cartas, open(destino, "w", encoding="utf-8"), ensure_ascii=False)
    n = len(cartas)
    c["log"]("  cartas.json: %d cartas" % n)
    shutil.rmtree(tmp, ignore_errors=True)


# Respaldo libre: si falta una tipografia con licencia (las de Yu-Gi-Oh!, que no se distribuyen), se usa Crimson Text
# (viene en fuentes_libres/ del paquete; si no estuviera, se baja)
# (SIL Open Font License 1.1, Sebastian Kosch) y se guarda con el nombre que espera el resto. Se ve parecida, no igual.
LIBRES = {
    "Stone Serif Semibold.ttf": "CrimsonText-SemiBold.ttf",
    "Yu-Gi-Oh! ITC Stone Serif LT Italic.ttf": "CrimsonText-Italic.ttf",
    "Yu-Gi-Oh! ITC Stone Serif Small Caps Bold.ttf": "CrimsonText-Bold.ttf",
    "Yu-Gi-Oh! Matrix Regular Small Caps 1.ttf": "CrimsonText-Bold.ttf",
    "Yu-Gi-Oh! Matrix Regular Small Caps 2.ttf": "CrimsonText-Bold.ttf",
    "Yu-Gi-Oh! Matrix Book.ttf": "CrimsonText-Regular.ttf",
}
LIBRES_URLS = ["https://raw.githubusercontent.com/google/fonts/main/ofl/crimsontext/%s",
               "https://cdn.jsdelivr.net/gh/google/fonts@main/ofl/crimsontext/%s"]
LIBRES_AVISO = ("Fuentes de respaldo: Crimson Text, (c) Sebastian Kosch, SIL Open Font License 1.1 "
                "(https://openfontlicense.org). Se usan solo porque faltaban las tipografias originales de las cartas.\n")


def _bajar_fuente(nombre, destino):
    """Baja un .ttf libre probando cada espejo; comprueba que parezca una fuente. Devuelve True si quedo bien."""
    import urllib.request
    for plantilla in LIBRES_URLS:
        try:
            with urllib.request.urlopen(plantilla % nombre, timeout=30) as r:
                datos = r.read()
            if len(datos) > 20000 and datos[:4] in (b"\x00\x01\x00\x00", b"true", b"OTTO"):
                with open(destino, "wb") as f:
                    f.write(datos)
                return True
        except Exception:
            continue
    return False


def etapa_fuentes(c, bajar=None):
    bajar = bajar or _bajar_fuente
    dest = os.path.join(c["salida"], "fuentes")
    os.makedirs(dest, exist_ok=True)
    sustituidas = []
    sin_resolver = []
    previas = []
    try:
        previas = open(os.path.join(dest, "FUENTES_LIBRES.txt"), encoding="utf-8").read().split("Sustituidas: ")[1].strip().split(", ")
    except (OSError, IndexError):
        pass
    for f in FUENTES:
        if os.path.isfile(os.path.join(dest, f)) and f not in previas and not any(
                os.path.isfile(os.path.join(o, f)) for o in (c.get("fuentes", ""), os.path.join(AQUI, "fuentes")) if o):
            continue   # ya hay una original instalada de antes: no la piso con una libre
        for origen in (c.get("fuentes", ""), os.path.join(AQUI, "fuentes")):
            p = os.path.join(origen, f) if origen else ""
            if p and os.path.isfile(p):
                shutil.copyfile(p, os.path.join(dest, f))
                break
        else:
            libre = LIBRES.get(f)
            incluida = os.path.join(AQUI, "fuentes_libres", libre) if libre else ""
            if incluida and os.path.isfile(incluida):   # viene en el paquete (OFL): no hay que bajar nada
                shutil.copyfile(incluida, os.path.join(dest, f))
                sustituidas.append(f)
                continue
            if libre and c.get("descargar", True):
                cache = os.path.join(c["salida"], "herramientas", "fuentes_libres")
                os.makedirs(cache, exist_ok=True)
                local = os.path.join(cache, libre)
                if os.path.isfile(local) or bajar(libre, local):
                    shutil.copyfile(local, os.path.join(dest, f))
                    sustituidas.append(f)
                    continue
            sin_resolver.append(f)
    if sin_resolver:
        raise RuntimeError("Faltan las fuentes de las cartas (tipografias de Yu-Gi-Oh!, no se distribuyen) y no pude bajar las libres de respaldo: "
                           + ", ".join(sin_resolver) + ". Copialas en la carpeta 'fuentes' que esta junto al launcher, o revisa tu conexion.")
    c["datos"]["fuentes_libres"] = sustituidas
    if sustituidas:
        open(os.path.join(dest, "FUENTES_LIBRES.txt"), "w", encoding="utf-8").write(
            LIBRES_AVISO + "Sustituidas: " + ", ".join(sustituidas) + "\n")
        c["log"]("  %d fuentes originales no estaban: uso Crimson Text (libre) en su lugar; las cartas se ven parecidas, no iguales" % len(sustituidas))
    c["log"]("  %d fuentes listas" % len(FUENTES))


RE_BASE = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-%s.zip"
RE_SO = {"win32": "windows", "linux": "ubuntu", "darwin": "macos"}   # solo "windows" esta comprobado en la pagina de releases
PAQUETES = {"PIL": "pillow", "numpy": "numpy", "cv2": "opencv-python", "pefile": "pefile"}


def asegurar_paquetes(log):
    """Instala con pip lo que falte para las etapas de imagen (pillow, numpy, opencv-python)."""
    if FROZEN:
        return   # Pillow, NumPy y OpenCV ya vienen dentro del .exe
    falta = []
    for mod, pip in PAQUETES.items():
        r = subprocess.run([sys.executable, "-c", "import " + mod], capture_output=True, creationflags=(0x08000000 if sys.platform=="win32" else 0))
        if r.returncode != 0:
            falta.append(pip)
    if falta:
        log("  instalando paquetes de Python: " + ", ".join(falta))
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--user"] + falta, capture_output=True, text=True, creationflags=(0x08000000 if sys.platform=="win32" else 0))
        if r.returncode != 0:
            raise RuntimeError("pip no pudo instalar " + ", ".join(falta) + ": " + r.stderr.strip()[-300:])


def escritorio():
    """Carpeta Escritorio del usuario (en Windows respeta OneDrive/ubicacion movida)."""
    if sys.platform == "win32":
        try:
            import ctypes
            buf = ctypes.c_wchar_p()
            g = (ctypes.c_ubyte * 16)(*bytes.fromhex("3acc bfb4 2cdb 4c42 b029 7fe99a87c641".replace(" ", "")))
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(buf)) == 0 and buf.value \
                    and os.path.isdir(buf.value):
                return buf.value
        except Exception:
            pass
    d = os.path.join(os.path.expanduser("~"), "Desktop")
    return d if os.path.isdir(d) else os.path.expanduser("~")


def en_onedrive(p):
    """True si la carpeta esta dentro de OneDrive (se sincronizaria con la nube: miles de imagenes, varios GB)."""
    q = os.path.abspath(str(p)).lower().replace("/", "\\")
    for v in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        base = os.environ.get(v, "")
        if base and (q == base.lower().replace("/", "\\") or q.startswith(base.lower().replace("/", "\\").rstrip("\\") + "\\")):
            return True
    return "\\onedrive" in q


def carpeta_por_defecto():
    """Fuera de OneDrive: en Windows C:\\JOEY HD (o la carpeta local de datos si no se puede crear); en otros sistemas, el escritorio."""
    if sys.platform == "win32":
        for base in (os.environ.get("SystemDrive", "C:") + "\\", os.environ.get("LOCALAPPDATA", "")):
            if not base:
                continue
            d = os.path.join(base, "JOEY HD")
            try:
                os.makedirs(d, exist_ok=True)
                if not en_onedrive(d):
                    return d
            except OSError:
                continue
    return os.path.join(escritorio(), "JOEY HD")


def _exe_re():
    return "realesrgan-ncnn-vulkan" + (".exe" if sys.platform == "win32" else "")


def re_valido(exe):
    """El exe sirve si tiene al lado la carpeta models con el modelo que usamos (x4plus-anime)."""
    d = os.path.dirname(exe)
    return os.path.isfile(exe) and os.path.isfile(os.path.join(d, "models", "realesrgan-x4plus-anime.param"))


def buscar_realesrgan(extra=(), profundidad=5, parar=None):
    """Busca un Real-ESRGAN ya instalado: carpetas dadas, esta carpeta, escritorio/descargas/documentos, PATH y
    raices de los discos (poco profundo). Devuelve la ruta del exe o ''."""
    nm = _exe_re()
    w = shutil.which(nm)
    if w and re_valido(w):
        return w
    home = os.path.expanduser("~")
    raices = list(extra) + [AQUI, os.path.dirname(AQUI), escritorio(), os.path.join(home, "Downloads"),
                            os.path.join(home, "Documents"), os.path.join(home, "Descargas"), home]
    if sys.platform == "win32":
        import string
        raices += ["%s:\\" % l for l in string.ascii_uppercase if os.path.isdir("%s:\\" % l)]
    vistos = set()
    for r in raices:
        if not r or r in vistos or not os.path.isdir(r):
            continue
        vistos.add(r)
        base = r.rstrip("\\/").count(os.sep)
        prof = profundidad if len(r) > 4 else 3   # raiz de disco: menos profundo
        for raiz, dirs, fs in os.walk(r):
            if parar and parar():
                return ""
            if raiz.rstrip("\\/").count(os.sep) - base >= prof:
                dirs[:] = []
            dirs[:] = [d for d in dirs if d.lower() not in ("windows", "$recycle.bin", "system volume information",
                                                          "program files", "program files (x86)", "appdata", "node_modules", ".git")]
            if nm in fs and re_valido(os.path.join(raiz, nm)):
                return os.path.join(raiz, nm)
    return ""


def asegurar_realesrgan(c):
    """Devuelve la ruta de realesrgan-ncnn-vulkan; la descarga (release oficial de GitHub) si no esta."""
    dest = os.path.join(c["salida"], "herramientas", "realesrgan")
    exe_nm = "realesrgan-ncnn-vulkan" + (".exe" if sys.platform == "win32" else "")

    def buscar_exe():
        for raiz, _, fs in os.walk(dest):
            if exe_nm in fs:
                return os.path.join(raiz, exe_nm)
        return ""
    ya = buscar_exe() if os.path.isdir(dest) else ""
    if ya:
        return ya
    c["log"]("  buscando un Real-ESRGAN ya instalado en este equipo...")
    ya = buscar_realesrgan(parar=CANCELAR.is_set)
    if ya:
        c["log"]("  uso el que ya tienes: " + ya)
        c["datos"].setdefault("descargas", {})["realesrgan"] = {"local": ya}
        return ya
    so = RE_SO.get(sys.platform)
    if not so:
        raise RuntimeError("Sistema no soportado para descargar Real-ESRGAN")
    import urllib.request
    import zipfile
    url = RE_BASE % so
    os.makedirs(dest, exist_ok=True)
    zp = os.path.join(dest, "realesrgan.zip")
    c["log"]("  descargando Real-ESRGAN (~50 MB) de " + url)
    urllib.request.urlretrieve(url, zp)
    h = hashlib.sha256(open(zp, "rb").read()).hexdigest()
    c["datos"].setdefault("descargas", {})["realesrgan"] = {"url": url, "sha256": h}
    with zipfile.ZipFile(zp) as z:
        z.extractall(dest)
    os.remove(zp)
    exe = buscar_exe()
    if not exe:
        raise RuntimeError("El zip de Real-ESRGAN no trae " + exe_nm)
    if sys.platform != "win32":
        os.chmod(exe, 0o755)
    c["log"]("  Real-ESRGAN listo (sha256 " + h[:16] + "...)")
    return exe


CUGAN_BASE = "https://github.com/nihui/realcugan-ncnn-vulkan/releases/download/20220728/realcugan-ncnn-vulkan-20220728-%s.zip"
CUGAN_SO = {"win32": "windows", "linux": "ubuntu", "darwin": "macos"}


def asegurar_realcugan(c):
    """Real-CUGAN (nihui, MIT): mas fiel al original y mas rapido que el modelo anterior. Se baja de su release
    oficial de GitHub. Devuelve la ruta o "" (entonces se usa Real-ESRGAN como antes)."""
    if not c.get("descargar", True):
        return ""
    dest = os.path.join(c["salida"], "herramientas", "realcugan")
    exe_nm = "realcugan-ncnn-vulkan" + (".exe" if sys.platform == "win32" else "")

    def buscar_exe():
        for raiz, _, fs in os.walk(dest):
            if exe_nm in fs and os.path.isdir(os.path.join(raiz, "models-se")):
                return os.path.join(raiz, exe_nm)
        return ""
    ya = buscar_exe() if os.path.isdir(dest) else ""
    if ya:
        return ya
    so = CUGAN_SO.get(sys.platform)
    if not so:
        return ""
    try:
        import urllib.request
        import zipfile
        url = CUGAN_BASE % so
        os.makedirs(dest, exist_ok=True)
        zp = os.path.join(dest, "realcugan.zip")
        c["log"]("  descargando Real-CUGAN de " + url)
        urllib.request.urlretrieve(url, zp)
        h = hashlib.sha256(open(zp, "rb").read()).hexdigest()
        c["datos"].setdefault("descargas", {})["realcugan"] = {"url": url, "sha256": h}
        with zipfile.ZipFile(zp) as z:
            z.extractall(dest)
        os.remove(zp)
        exe = buscar_exe()
        if exe and sys.platform != "win32":
            os.chmod(exe, 0o755)
        if exe:
            c["log"]("  Real-CUGAN listo (sha256 " + h[:16] + "...)")
        return exe
    except Exception as e:
        c["log"]("  no pude descargar Real-CUGAN (%s); uso Real-ESRGAN" % e)
        return ""


def ruta_xbrz():
    """xbrz_cli (GPL v3, fuente en la carpeta xbrz del paquete): escala las imagenes muy pequenas."""
    exe = os.path.join(AQUI, "xbrz", "xbrz_cli" + (".exe" if sys.platform == "win32" else ""))
    return exe if os.path.isfile(exe) else ""


def motor_ia(c):
    """(argumentos de la IA para las etapas de cartas e interfaz): Real-CUGAN si esta; si no, Real-ESRGAN."""
    if c.get("realcugan") is None:
        c["realcugan"] = asegurar_realcugan(c)
    if c.get("realcugan"):
        return ["--exe", c["realcugan"], "--motor", "cugan"]
    return ["--exe", c["realesrgan"]] if c.get("realesrgan") else []


# ---------------------------------------------------------------- actualizar sin mezclar versiones
# Subir el numero cuando cambie COMO se hace una parte: al actualizar se rehace esa parte y se borra la vieja.
VERSIONES = {"cartas": 1, "clasicas": 1, "interfaz": 1, "port": 1}
MARCA = "version.txt"                             # va dentro de cada carpeta de imagenes
CALIDAD = {"normal": 0, "esrgan": 1, "cugan": 2}  # para no cambiar algo bueno por algo peor


def _motor(c):
    m = motor_ia(c)
    return "cugan" if "cugan" in m else ("esrgan" if m else "normal")


def _leer_marca(d):
    try:
        return open(os.path.join(d, MARCA), encoding="utf-8").read().strip()
    except OSError:
        return ""


def _poner_marca(d, marca):
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, MARCA), "w", encoding="utf-8") as f:
        f.write(marca + "\n")


def _pngs(d):
    return [os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs if f.lower().endswith(".png")]


def _marca_actual(c, nombre, parte):
    """Con que version se hizo la carpeta. Las instalaciones de la beta 0.5 y anteriores no lo guardaban: son de
    Real-CUGAN solo si TODAS sus imagenes son posteriores a la descarga de Real-CUGAN. Si se borraron las
    herramientas, se mira importado.json (una etapa de interfaz de segundos salto lo viejo: no cuenta)."""
    d = os.path.join(c["salida"], nombre)
    m = _leer_marca(d)
    if m:
        return m
    if parte == "clasicas":
        return ""
    tool = os.path.join(c["salida"], "herramientas", "realcugan")
    try:
        if min(os.path.getmtime(p) for p in _pngs(d)) >= os.path.getmtime(tool):
            return "%s-1-cugan" % parte
    except (OSError, ValueError):
        datos = c.get("datos") or {}
        seg = datos.get("etapas", {}).get("interfaz", {}).get("segundos", 0)
        if not os.path.isdir(tool) and "realcugan" in datos.get("descargas", {}) and (parte == "cartas" or seg > 300):
            return "%s-1-cugan" % parte
    return "%s-0-esrgan" % parte


LETRA = {"yugi": "y", "kaiba": "k", "joey": "j"}   # carpeta de cada juego dentro de interfaz_hd
COMPLETA = "completa.json"


def _quitar_cortadas(d):
    """Una imagen a medio escribir (se cancelo o se apago el PC) se borra para que se haga de nuevo."""
    for p in _pngs(d):
        try:
            with open(p, "rb") as f:
                f.seek(0, 2)
                n = f.tell()
                f.seek(max(0, n - 12))
                bien = b"IEND" in f.read()
            if not bien:
                os.remove(p)
        except OSError:
            pass


def _leer_completa(d):
    try:
        return json.load(open(os.path.join(d, COMPLETA), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _se_puede_normal(c, nombre, parte):
    """Al actualizar sin que funcione la IA: rehacer en normal solo si lo que hay ya era normal y de otra version."""
    m = _marca_actual(c, nombre, parte)
    return m.endswith("-normal") and m != "%s-%d-normal" % (parte, VERSIONES[parte])


def juego_abierto(salida):
    """Windows no deja escribir un .exe en uso: mejor avisar al empezar que despues de una hora."""
    for exe in exes_instalados(salida):
        try:
            with open(os.path.join(salida, exe), "r+b"):
                pass
        except OSError:
            return exe
    return ""


def marcar_antiguas(c):
    """Al empezar, antes de descargar nada: deja anotada la version de las carpetas que aun no la tienen."""
    for nombre, parte in (("cartas_hd", "cartas"), ("cartas_base", "cartas"), ("interfaz_hd", "interfaz")):
        d = os.path.join(c["salida"], nombre)
        if os.path.isdir(d) and not _leer_marca(d) and _pngs(d):
            _poner_marca(d, _marca_actual(c, nombre, parte))


def carpeta_trabajo(c, nombre, parte, marca):
    """(carpeta donde trabajar, modo). modo: 'seguir' = misma version, solo lo que falte; 'nueva' = instalacion nueva;
    'cambiar' = se hace aparte en <nombre>_nueva y al terminar reemplaza a la vieja; 'dejar' = no tocar."""
    final = os.path.join(c["salida"], nombre)
    nueva, vieja = final + "_nueva", final + "_vieja"
    if os.path.isdir(vieja):   # se corto justo al cambiarlas
        if os.path.isdir(final):
            shutil.rmtree(vieja, ignore_errors=True)
        else:
            os.rename(vieja, final)
    if not os.path.isdir(final) or not _pngs(final):
        shutil.rmtree(nueva, ignore_errors=True)
        _poner_marca(final, marca)
        return final, "nueva"
    if c.get("reparar"):
        return final, "seguir"
    _quitar_cortadas(final)
    actual = _marca_actual(c, nombre, parte)
    if actual == marca:
        _poner_marca(final, marca)
        shutil.rmtree(nueva, ignore_errors=True)
        return final, "seguir"
    if CALIDAD.get(actual.rsplit("-", 1)[-1], 0) > CALIDAD.get(marca.rsplit("-", 1)[-1], 0):
        return final, "dejar"
    if os.path.isdir(nueva) and _leer_marca(nueva) != marca:
        shutil.rmtree(nueva, ignore_errors=True)
    _quitar_cortadas(nueva)
    _poner_marca(nueva, marca)
    return nueva, "cambiar"


def cambiar_carpeta(c, nombre):
    """<nombre>_nueva pasa a ser <nombre> y la vieja se borra. Si algo la tiene abierta, todo queda como estaba."""
    final = os.path.join(c["salida"], nombre)
    try:
        os.rename(final, final + "_vieja")
    except OSError:
        raise RuntimeError("No se pudo reemplazar %s: cierra el juego y las carpetas abiertas, y pulsa ACTUALIZAR de nuevo (lo ya hecho se conserva)" % nombre)
    try:
        os.rename(final + "_nueva", final)
    except OSError:
        os.rename(final + "_vieja", final)
        raise RuntimeError("No se pudo reemplazar %s: cierra el juego y pulsa ACTUALIZAR de nuevo (lo ya hecho se conserva)" % nombre)
    shutil.rmtree(final + "_vieja", ignore_errors=True)
    c["log"]("  %s: reemplazada por la nueva; la vieja se borro" % nombre)


def etapa_cartas_hd(c):
    asegurar_paquetes(c["log"])
    if not c.get("realesrgan") and c.get("descargar", True):
        try:
            c["realesrgan"] = asegurar_realesrgan(c)
        except Exception as e:
            c["log"]("  no pude descargar Real-ESRGAN (%s); sigo con escalado normal" % e)
    """Extrae las 777 cartas, las escala (Real-ESRGAN si se da --realesrgan; si no, escalado normal) -> cartas_hd,
    y rehace cada una SIN texto -> cartas_base (el juego dibuja el texto en el idioma elegido)."""
    dat = c["datos"]["archivos"]["Data.dat"]["ruta"]
    marca = "cartas-%d-%s" % (VERSIONES["cartas"], _motor(c))
    hd, modo_hd = carpeta_trabajo(c, "cartas_hd", "cartas", marca)
    if modo_hd == "dejar":
        c["log"]("  sin Real-CUGAN disponible: se conservan las cartas que ya tenias")
        return
    base, modo_base = carpeta_trabajo(c, "cartas_base", "cartas", marca)
    c["cartas_iguales"] = (modo_hd == modo_base == "seguir" and not c.get("reparar")
                           and len(_pngs(hd)) >= ESPERADAS["cartas_hd"] and len(_pngs(base)) >= ESPERADAS["cartas_base"])
    if c["cartas_iguales"]:
        c["log"]("  las cartas ya son de esta version: no se rehacen")
        return
    tmp = os.path.join(c["salida"], "_tmp_card")
    os.makedirs(tmp, exist_ok=True)
    py(os.path.join(AQUI, "joey_extract.py"), dat, tmp, "--only", "card")
    bmps = tmp
    for raiz, _, fs in os.walk(tmp):
        if any(f.lower().endswith(".bmp") for f in fs):
            bmps = raiz
            break
    args = [os.path.join(AQUI, "joey_upscale.py"), bmps, hd]
    ia = motor_ia(c)
    if ia:
        args += ia
    else:
        args += ["--sin-ia"]
        c["log"]("  aviso: sin Real-ESRGAN las cartas salen con escalado normal (mas borrosas)")
    if c.get("limite"):
        args += ["--limit", str(c["limite"])]
    if c.get("reparar") or modo_hd != "nueva":
        args += ["--saltar"]   # misma version, o una actualizacion que se corto: solo las que falten
    c["log"]("  escalando cartas...")
    try:
        py(*args, contar=(hd, c.get("limite") or 777))
    except RuntimeError as e:
        if "--sin-ia" in args:
            raise
        c["log"]("  la IA fallo (¿sin GPU con Vulkan?): %s" % str(e).splitlines()[-1])
        if modo_hd == "cambiar" and not _se_puede_normal(c, "cartas_hd", "cartas"):
            shutil.rmtree(hd, ignore_errors=True)
            shutil.rmtree(base, ignore_errors=True) if modo_base == "cambiar" else None
            c["log"]("  se conservan las cartas que ya tenias")
            shutil.rmtree(tmp, ignore_errors=True)
            return
        c["log"]("  repito con escalado normal")
        _poner_marca(hd, "cartas-%d-normal" % VERSIONES["cartas"])
        _poner_marca(base, "cartas-%d-normal" % VERSIONES["cartas"])
        i = args.index("--exe")
        py(*(args[:i] + ["--sin-ia"] + args[i + 2:]), contar=(hd, c.get("limite") or 777))
    env = dict(os.environ, JOEY_FONTS=os.path.join(c["salida"], "fuentes"))
    for grupo in (() if (c.get("reparar") and not c.get("plan", {}).get("base")) else ("normal", "efecto", "magia", "trampa")):
        c["log"]("  texto/base: " + grupo)
        r = _run(PYCMD + [os.path.join(AQUI, "joey_cartas_lote.py"), "--hd", hd, "--orig", bmps,
                  "--out", base, "--grupo", grupo, "--idioma", "eng", "--sin-texto",
                  "--json", os.path.join(c["salida"], "cartas.json")], env=env)
        if r.returncode != 0:
            raise RuntimeError((r.stdout + r.stderr).strip()[-600:])
    n = len([f for f in os.listdir(base) if f.endswith(".png") and f != "hoja.png"])
    c["log"]("  cartas_hd: %d | cartas_base: %d" % (len(_pngs(hd)), n))
    shutil.rmtree(tmp, ignore_errors=True)
    if modo_hd == "cambiar":
        cambiar_carpeta(c, "cartas_hd")
    if modo_base == "cambiar":
        cambiar_carpeta(c, "cartas_base")
    # El juego arma sus cartas con texto a partir de cartas_base: las viejas se borran y las vuelve a crear solo.
    shutil.rmtree(os.path.join(c["salida"], "PoC Data", "hd_cache", "cartas_texto"), ignore_errors=True)


def etapa_clasicas(c):
    """Cartas en formato del anime, armadas con piezas de cartas_hd (que sale de la etapa 4). Paleta oscura; --claro la cambia."""
    asegurar_paquetes(c["log"])
    hd = os.path.join(c["salida"], "cartas_hd")
    if not os.path.isdir(hd) or not [f for f in os.listdir(hd) if f.endswith(".png")]:
        raise RuntimeError("Faltan las cartas HD: corre antes la etapa 4")
    marca = "clasicas-%d-%s-%s" % (VERSIONES["clasicas"], "clara" if c.get("claro") else "oscura",
                                  _leer_marca(hd).rsplit("-", 1)[-1] or "normal")
    out, modo = carpeta_trabajo(c, "cartas_clasicas", "clasicas", marca)
    if modo == "dejar":   # distinta paleta o cartas: aqui no hay calidad que perder
        out, modo = os.path.join(c["salida"], "cartas_clasicas_nueva"), "cambiar"
        shutil.rmtree(out, ignore_errors=True)
        _poner_marca(out, marca)
    if modo == "seguir" and c.get("cartas_iguales", True) and not c.get("reparar") and len(_pngs(out)) >= ESPERADAS["cartas_clasicas"]:
        c["log"]("  las cartas clasicas ya son de esta version: no se rehacen")
        return
    env = dict(os.environ, JOEY_JSON=os.path.join(c["salida"], "cartas.json"), JOEY_FONTS=os.path.join(c["salida"], "fuentes"))
    args = PYCMD + [os.path.join(AQUI, "generar_clasicas.py"), hd, out] + (["--claro"] if c.get("claro") else [])
    r = _run(args, env=env)
    if r.returncode != 0:
        raise RuntimeError((r.stdout + r.stderr).strip()[-600:])
    c["log"]("  " + r.stdout.strip().splitlines()[-1])
    if modo == "cambiar":
        cambiar_carpeta(c, "cartas_clasicas")


def etapa_glosario(c):
    """Hojas PNG con todas las cartas HD (id + nombre). Con --referencia compara con otra carpeta cartas_hd
    (la tuya) y marca en rojo las distintas; diferencias.txt lista cuales."""
    asegurar_paquetes(c["log"])
    hd = os.path.join(c["salida"], "cartas_hd")
    if not os.path.isdir(hd):
        raise RuntimeError("Faltan las cartas HD: corre antes la etapa 4")
    if c.get("cartas_iguales") and not c.get("referencia") and _pngs(os.path.join(c["salida"], "glosario")):
        c["log"]("  las cartas no cambiaron: se deja el glosario que hay")
        return
    args = PYCMD + [os.path.join(AQUI, "joey_glosario.py"), hd, os.path.join(c["salida"], "glosario"),
            "--json", os.path.join(c["salida"], "cartas.json")]
    if c.get("referencia"):
        args += ["--ref", c["referencia"]]
    r = _run(args)
    if r.returncode != 0:
        raise RuntimeError((r.stdout + r.stderr).strip()[-600:])
    c["log"]("  " + r.stdout.strip().splitlines()[-1])


VOCES = {89353958: "es", 145041724: "en"}   # Voice.dat de la version espanola (89 MB) e inglesa (145 MB)
IDIOMAS_TEXTO = {"Español": "spa", "English": "eng", "Français": "fra", "Deutsch": "ger", "Italiano": "ita", "日本語": "jpn"}


def idioma_voz(ruta):
    """'es' / 'en' si el archivo es un Voice.dat conocido; None si no (solo se admiten espanol e ingles)."""
    try:
        with open(ruta, "rb") as f:
            if f.read(8) != MAGIA:
                return None
        return VOCES.get(os.path.getsize(ruta))
    except OSError:
        return None


EXT_JUEGO = ".exe" if sys.platform == "win32" else ".x86_64"
NOMBRE_JUEGO = "Power of Chaos HD"   # un solo exe: abre el selector con Yugi, Kaiba y Joey
GAME_EXE = NOMBRE_JUEGO + EXT_JUEGO


def _iguales(a, b):
    """Mismo contenido (no solo mismo tamano)."""
    if os.path.getsize(a) != os.path.getsize(b):
        return False
    with open(a, "rb") as fa, open(b, "rb") as fb:
        while True:
            x = fa.read(1 << 20)
            if x != fb.read(1 << 20):
                return False
            if not x:
                return True


def exes_instalados(salida):
    return [GAME_EXE] if os.path.isfile(os.path.join(salida, GAME_EXE)) else []


def copiar_juego(c):
    """El paquete trae el juego exportado (JoeyPassionHD.exe/.pck) en la subcarpeta 'juego' junto al launcher. Se
    copia UNA vez como "Power of Chaos HD.exe" + ".pck": abre el selector de Shinigamy (Yugi, Kaiba, Joey) y los
    tres juegos usan la misma PoC Data (cartas desbloqueadas compartidas)."""
    origen = os.path.join(AQUI, "juego")
    if not os.path.isdir(origen):
        c["log"]("  (no hay carpeta 'juego' junto al launcher: solo se preparan los datos)")
        return
    n = 0
    for f in os.listdir(origen):
        src = os.path.join(origen, f)
        if not os.path.isfile(src):
            continue
        base, ext = os.path.splitext(f)
        destinos = [NOMBRE_JUEGO + ext] if base == "JoeyPassionHD" else [f]
        for nombre in destinos:
            dst = os.path.join(c["salida"], nombre)
            if not (os.path.exists(dst) and _iguales(src, dst)):   # por contenido, no por tamano
                try:
                    shutil.copyfile(src, dst + ".nuevo")
                    os.replace(dst + ".nuevo", dst)
                except OSError:
                    try:
                        os.remove(dst + ".nuevo")
                    except OSError:
                        pass
                    raise RuntimeError("No se pudo reemplazar %s: cierra el juego y pulsa ACTUALIZAR de nuevo" % nombre)
                n += 1
            if ext == ".x86_64":
                os.chmod(dst, 0o755)   # Linux: copyfile no conserva el permiso de ejecucion
    c["log"]("  juego copiado: %s (%d archivos)" % (GAME_EXE, n))


def etapa_voz(c):
    """Copia el Voice.dat elegido (espanol o ingles) a <salida>/voces y guarda el idioma de texto por defecto en
    poc_config.json (lo lee el port)."""
    cfgp = os.path.join(c["salida"], "poc_config.json")
    cfg = json.load(open(cfgp, encoding="utf-8")) if os.path.exists(cfgp) else {}
    cfg["idioma_texto"] = c.get("idioma_texto") or cfg.get("idioma_texto", "spa")
    cfg["data_dat"] = c["datos"]["archivos"]["Data.dat"]["ruta"]   # el juego la usa para no pedir rutas
    copiar_juego(c)
    vs = c.get("voice") or []
    if isinstance(vs, str):
        vs = [vs]
    for v in [x for x in vs if x]:
        lg = idioma_voz(v)
        if not lg:
            raise RuntimeError("Voice.dat no reconocido: solo se admite el de la version espanola (89 MB) o la inglesa (145 MB)")
        # Joey HD: las voces se convierten dentro de PoC Data (etapa port); no se copia el Voice.dat.
        cfg.setdefault("voces", {})[lg] = v
        c["log"]("  voz %s lista" % lg)
    json.dump(cfg, open(cfgp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    c["log"]("  texto por defecto: " + cfg["idioma_texto"])


def etapa_interfaz(c):
    """Escala con Real-ESRGAN toda la interfaz de cada juego (y\\, k\\, j\\, cursor\\ y mini\\: unas 7.000 imagenes
    con los 3) -> interfaz_hd, repara las danadas y rehace del original las 10 de Joey que la IA estropea."""
    asegurar_paquetes(c["log"])
    if not c.get("realesrgan") and c.get("descargar", True):
        try:
            c["realesrgan"] = asegurar_realesrgan(c)
        except Exception as e:
            c["log"]("  no pude descargar Real-ESRGAN (%s); sigo con escalado normal" % e)
    marca = "interfaz-%d-%s" % (VERSIONES["interfaz"], _motor(c))
    out, modo_c = carpeta_trabajo(c, "interfaz_hd", "interfaz", marca)
    if modo_c == "dejar":
        c["log"]("  sin Real-CUGAN disponible: se conserva la interfaz que ya tenias")
        return
    juegos = c["datos"].get("juegos") or {"joey": c["datos"]["archivos"]}
    if modo_c == "seguir" and not c.get("reparar"):
        # Un juego que en otra actualizacion no se eligio conserva lo viejo, con su propia marca: ahora le toca.
        for j in juegos:
            d = os.path.join(out, LETRA[j])
            if _leer_marca(d) not in ("", marca):
                c["log"]("  %s: su interfaz es de una version anterior, se rehace" % NOMBRE_EXE[j])
                shutil.rmtree(d, ignore_errors=True)
        lista = _leer_completa(out)
        if lista.get("marca") == marca and set(juegos) <= set(lista.get("juegos", [])) and len(_pngs(out)) >= lista.get("imagenes", 1):
            c["log"]("  la interfaz ya es de esta version: no se rehace")
            return
    if modo_c == "cambiar":
        c["log"]("  la interfaz es de una version anterior: se rehace aparte y al terminar reemplaza a la vieja")
    total = c.get("limite") or sum({"yugi": 2060, "kaiba": 2500, "joey": 2550}.get(j, 2500) for j in juegos)
    for juego, arch in juegos.items():
        dat = arch["Data.dat"]["ruta"]
        base = [os.path.join(AQUI, "joey_upscale_ui.py"), dat, out]
        if c.get("limite"):
            base += ["--limit", str(c["limite"])]
        modo = (motor_ia(c) or ["--sin-ia"]) + (["--xbrz", ruta_xbrz()] if ruta_xbrz() else [])
        repaso = modo_c == "seguir" and bool(_pngs(os.path.join(out, LETRA[juego])))
        c["log"]("  %s: %s" % (NOMBRE_EXE[juego], "revisando la interfaz que ya tienes (solo se hace lo que falte)..." if repaso
                 else "escalando la interfaz (puede tardar mucho con IA)..."))
        try:
            rapido = ["--rapido", "--lote", "20"] if c.get("rapido") else ["--lote", "5"]
            py(*(base + modo + rapido), contar=(out, total))
            # Cada imagen ya se compara con la original al crearla (dano() en joey_upscale_ui.py, mas estricto que este
            # repaso) y la revision final abre todas: el repaso lento queda solo para "Verificar y reparar".
            if "--exe" in modo and c.get("reparar"):
                c["log"]("  %s: comprobando imagen por imagen; solo se rehacen las danadas (unos minutos)" % NOMBRE_EXE[juego])
                py(*(base + modo + ["--reparar", "--lote", "5"]))
        except RuntimeError as e:
            if "--sin-ia" in modo:
                raise
            if modo_c == "cambiar" and not _se_puede_normal(c, "interfaz_hd", "interfaz"):
                c["log"]("  la IA fallo (%s): se conserva la interfaz que ya tenias" % str(e).splitlines()[-1])
                return
            c["log"]("  la IA fallo (%s); repito con escalado normal" % str(e).splitlines()[-1])
            _poner_marca(out, "interfaz-%d-normal" % VERSIONES["interfaz"])
            py(*(base + ["--sin-ia"]), contar=(out, total))
        if juego == "joey":
            py(os.path.join(AQUI, "fix_manual.py"), dat, out)
    n = len(_pngs(out))
    if modo_c == "cambiar":
        # Un juego instalado que esta vez no se eligio conserva lo suyo, marcado como viejo para cuando se elija.
        final = os.path.join(c["salida"], "interfaz_hd")
        vieja = _marca_actual(c, "interfaz_hd", "interfaz")
        for j, letra in LETRA.items():
            d = os.path.join(final, letra)
            if j not in juegos and os.path.isdir(d):
                shutil.rmtree(os.path.join(out, letra), ignore_errors=True)
                shutil.copytree(d, os.path.join(out, letra))
                _poner_marca(os.path.join(out, letra), _leer_marca(d) or vieja)
                c["log"]("  %s: no se eligio esta vez, conserva su interfaz anterior" % NOMBRE_EXE[j])
        cambiar_carpeta(c, "interfaz_hd")
    final = os.path.join(c["salida"], "interfaz_hd")
    antes = _leer_completa(final)
    ya = [j for j in antes.get("juegos", []) if _leer_marca(os.path.join(final, LETRA[j])) in ("", marca)] if antes.get("marca") == marca else []
    if _leer_marca(final) == marca:
        json.dump({"marca": marca, "juegos": sorted(set(ya) | set(juegos)), "imagenes": len(_pngs(final))},
                  open(os.path.join(final, COMPLETA), "w", encoding="utf-8"))
    c["log"]("  interfaz_hd: %d imagenes" % n)


def _voces_juego(c, juego, arch):
    """Voice.dat de un juego. Joey admite espanol e ingles (el elegido en la ventana, o los que esten en su carpeta)."""
    if juego != "joey":
        return [arch["Voice.dat"]["ruta"]] if "Voice.dat" in arch else []
    vs = c.get("voice") or []
    vs = [v for v in ([vs] if isinstance(vs, str) else vs) if v]
    if not vs:
        carpeta = os.path.dirname(arch["Data.dat"]["ruta"])
        for f in sorted(os.listdir(carpeta)):
            p = os.path.join(carpeta, f)
            if f.lower().endswith(".dat") and idioma_voz(p) and idioma_voz(p) not in [idioma_voz(x) for x in vs]:
                vs.append(p)
    if not vs and "Voice.dat" in arch:   # copia en otro idioma (frances, aleman, italiano...): sus propias voces
        vs = [arch["Voice.dat"]["ruta"]]
    return vs


def etapa_port(c):
    """Convierte cada juego al formato que lee el port de Shinigamy19 (PoC Data/resources: tablas, graficos, layouts,
    mazos, voces y la imagen del motor sacada de su exe) y deja PoC Data/hd.cfg apuntando a la carpeta de
    instalacion, donde estan interfaz_hd, cartas_hd, cartas_base y fuentes."""
    asegurar_paquetes(c["log"])
    juegos = c["datos"].get("juegos") or {"joey": c["datos"]["archivos"]}
    poc = os.path.join(c["salida"], "PoC Data")
    res = os.path.join(poc, "resources")
    try:
        hechos = set(json.load(open(os.path.join(res, "inventory.json"), encoding="utf-8")).get("games", {}))
    except Exception:
        hechos = set()
    if hechos and c["datos"].get("version_port", 1) != VERSIONES["port"]:
        c["log"]("  los datos del juego son de una version anterior: se convierten de nuevo")
        hechos = set()
    # orden: el comun (cartas y tablas) lo deja el ultimo con mas prioridad (Joey)
    for juego in [j for j in ("yugi", "kaiba", "joey") if j in juegos]:
        arch = juegos[juego]
        exe = arch.get(JUEGOS[juego]) or arch.get("joey_pc.exe")
        if not exe:
            raise RuntimeError("Falta %s en la carpeta de %s: el motor del port necesita leerlo" % (JUEGOS[juego], NOMBRE_EXE[juego]))
        if juego in hechos and not c.get("reparar"):
            c["log"]("  %s: ya convertido" % NOMBRE_EXE[juego])
            continue
        args = [os.path.join(AQUI, "poc_convert.py"), "--game", juego, "--data", arch["Data.dat"]["ruta"], "--exe", exe["ruta"],
                "--out", res, "--pocextract", AQUI, "--work", os.path.join(poc, "temp", "conversion_" + juego)]
        for v in _voces_juego(c, juego, arch):
            args += ["--voice", v]
        c["log"]("  %s: convirtiendo el juego para el port (unos minutos)..." % NOMBRE_EXE[juego])
        py(*args, contar=(res, 3600 * len(juegos)))
        shutil.rmtree(os.path.join(poc, "temp", "conversion_" + juego), ignore_errors=True)
    try:
        os.rmdir(os.path.join(poc, "temp"))
    except OSError:
        pass
    # Clave verde de Joey siempre al final (rapido, no toca lo ya limpio). Arregla tambien instalaciones
    # hechas con el launcher .exe antes del 21-12-2026, donde no se aplicaba (fondos verdes en Joey).
    if os.path.isdir(os.path.join(res, "joey")):
        sys.path.insert(0, AQUI)
        import fix_green
        n = len(fix_green.run(res))
        if n:
            c["log"]("  quitado el verde de la clave en %d graficos de Joey" % n)
    c["datos"]["version_port"] = VERSIONES["port"]
    with open(os.path.join(poc, "hd.cfg"), "w", encoding="utf-8") as f:
        f.write('[hd]\n\ndir="%s"\nenabled=true\n' % c["salida"].replace("\\", "/"))
    # Idioma del juego = idioma de texto elegido en el launcher (el port lo lee de content.cfg).
    letra = {"spa": "s", "eng": "e", "fra": "f", "ger": "g", "ita": "i", "jpn": "j"}.get(c.get("idioma_texto") or "spa", "s")
    cfg = os.path.join(poc, "content.cfg")
    lineas = open(cfg, encoding="utf-8").read().splitlines() if os.path.exists(cfg) else []
    lineas = [l for l in lineas if not l.startswith("language=")]
    if "[preferences]" not in lineas:
        lineas += ["", "[preferences]"]
    lineas.insert(lineas.index("[preferences]") + 1, 'language="%s"' % letra)
    open(cfg, "w", encoding="utf-8").write("\n".join(lineas).strip() + "\n")
    c["log"]("  PoC Data listo; graficos HD en la carpeta de instalacion")


def etapa_pendiente(nombre):
    def f(c):
        c["log"]("  (etapa pendiente: " + nombre + ")")
    return f


FUNCS = {1: etapa_comprobar, 2: etapa_tablas, 3: etapa_fuentes,
         4: etapa_cartas_hd, 5: etapa_clasicas, 6: etapa_interfaz, 7: etapa_glosario, 8: etapa_voz, 9: etapa_port}


PESOS = {1: 1, 2: 2, 3: 1, 4: 40, 5: 5, 6: 45, 7: 2, 8: 2, 9: 4}   # peso de cada etapa en la barra de progreso


ESPERADAS = {"cartas_hd": 777, "cartas_base": 775, "cartas_clasicas": 775, "interfaz_hd": 2547}


def _png_valido(f):
    from PIL import Image   # si falta Pillow, que falle fuerte: nunca borrar por no poder verificar
    try:
        with Image.open(f) as im:
            im.verify()
        return os.path.getsize(f) > 0
    except Exception:
        return False


def verificar_instalacion(c, borrar=True):
    """Revisa las carpetas generadas: borra los PNG danados (vacios o cortados) y dice que etapas hay que rehacer.
    Devuelve (etapas, informe). La interfaz se rehace siempre: solo escala lo que falta y es rapido si esta completa."""
    from collections import OrderedDict
    salida = c["salida"]
    informe = OrderedDict()
    for carpeta in ("cartas_hd", "cartas_base", "cartas_clasicas", "interfaz_hd"):
        d = os.path.join(salida, carpeta)
        buenos = malos = 0
        if os.path.isdir(d):
            for raiz, _, fs in os.walk(d):
                for f in fs:
                    if not f.lower().endswith(".png") or f == "hoja.png":
                        continue
                    p = os.path.join(raiz, f)
                    if _png_valido(p):
                        buenos += 1
                    else:
                        malos += 1
                        if borrar:
                            try:
                                os.remove(p)
                            except OSError:
                                pass
        informe[carpeta] = (buenos, malos)
        c["log"]("  %s: %d bien, %d danadas%s" % (carpeta, buenos, malos, " (borradas)" if borrar else ""))
    hd, base, clas = (informe[k][0] for k in ("cartas_hd", "cartas_base", "cartas_clasicas"))
    falta_hd = hd < ESPERADAS["cartas_hd"]
    falta_base = base < ESPERADAS["cartas_base"] or falta_hd
    falta_clas = clas < ESPERADAS["cartas_clasicas"] or falta_hd
    etapas = {4} if (falta_hd or falta_base) else set()
    if falta_clas:
        etapas.add(5)
    etapas.add(6)
    if falta_hd or falta_base or falta_clas:
        etapas.add(7)
    c["plan"] = {"hd": falta_hd, "base": falta_base}
    # los archivos del juego, las voces y la configuracion tambien se revisan (etapa 8)
    for f in ("cartas.json", "poc_config.json"):
        if not os.path.isfile(os.path.join(salida, f)):
            c["log"]("  falta %s: se vuelve a crear" % f)
            if f == "cartas.json":
                etapas.add(2)
    if borrar:   # solo en "Verificar y reparar"; en la revision final no se rehace nada
        c["log"]("  se revisara/rehara: " + (", ".join(ETAPAS[n] for n in sorted(etapas)) or "nada") + (" (la interfaz solo escala lo que falte)" if 6 in etapas else ""))
    return etapas, informe


def esperadas_interfaz(c):
    """Cuantas imagenes de interfaz deben salir con los juegos elegidos (se cuentan en sus Data.dat)."""
    try:
        sys.path.insert(0, AQUI)
        import joey_extract as JE
        import joey_upscale_ui as UI
        nombres = set()
        for arch in (c["datos"].get("juegos") or {"joey": c["datos"]["archivos"]}).values():
            with open(arch["Data.dat"]["ruta"], "rb") as f:
                ent = JE.read_index(f)
            dirs = UI.carpetas_del_juego(ent)
            nombres |= {os.path.splitext(e[0].lower())[0] for e in ent
                        if e[0].lower().startswith(dirs) and e[0].lower().endswith((".bmp", ".yga"))}
        return len(nombres)
    except Exception:
        return ESPERADAS["interfaz_hd"]


def revision_final(c, etapas):
    """Despues de instalar: cuenta y valida lo generado (sin borrar nada). Devuelve la lista de problemas, vacia si todo esta bien."""
    c["log"]("[revision final]")
    _et, inf = verificar_instalacion(c, borrar=False)
    pedidas = {"cartas_hd": 4 in etapas, "cartas_base": 4 in etapas, "cartas_clasicas": 5 in etapas, "interfaz_hd": 6 in etapas}
    problemas = []
    for k, (bien, mal) in inf.items():
        if not pedidas.get(k):
            continue
        if mal:
            problemas.append("%s: %d imagenes danadas" % (k, mal))
        esperadas = esperadas_interfaz(c) if k == "interfaz_hd" else ESPERADAS[k]
        if bien < esperadas:
            problemas.append("%s: faltan %d de %d" % (k, esperadas - bien, esperadas))
    for f in ("cartas.json", "poc_config.json"):
        if not os.path.isfile(os.path.join(c["salida"], f)):
            problemas.append("falta " + f)
    if os.path.isdir(os.path.join(AQUI, "juego")) and not exes_instalados(c["salida"]):
        problemas.append("faltan los ejecutables de los juegos")
    if problemas:
        c["log"]("  AVISO: " + "; ".join(problemas))
        c["log"]("  Usa 'Verificar y reparar' para regenerar lo que falta.")
    else:
        c["log"]("  Todo en orden: cartas, clasicas e interfaz completas y sin imagenes danadas.")
    return problemas


# --- voces de otros idiomas ----------------------------------------------------------------------------
LETRAS_VOZ = {"spanish": "s", "english": "e", "german": "g", "french": "f", "italian": "i", "japanese": "j"}
NOMBRES_VOZ = {"s": "español", "e": "inglés", "g": "alemán", "f": "francés", "i": "italiano", "j": "japonés"}


def _indice_voces(fh, tam):
    """[(juego, letra, tipo, archivo, posicion, tamano, comprimido)] de un Voice.dat; [] si no lo es."""
    if fh.read(8) != MAGIA:
        return []
    n = struct.unpack("<I", fh.read(4))[0]
    if not 0 < n <= 20000 or 12 + n * 268 > tam:
        return []
    tabla, filas = fh.read(n * 268), []
    for i in range(n):
        f = tabla[i * 268:(i + 1) * 268]
        nombre = bytes(((b << 4) | (b >> 4)) & 255 for b in f[:256].split(b"\0")[0]).decode("ascii", "replace").lower().replace("\\", "/")
        p = nombre.split("/")
        # Solo nombres simples: nada puede salir de la carpeta de voces.
        if len(p) != 4 or p[0] not in ("yugi", "kaiba", "joey") or p[1] not in LETRAS_VOZ or p[2] not in ("internal", "stream") \
                or not p[3].endswith(".wav") or not all(ch.isalnum() or ch in "._- " for ch in p[3]):
            continue
        filas.append((p[0], LETRAS_VOZ[p[1]], p[2], p[3]) + struct.unpack("<III", f[256:268]))
    return sorted(filas, key=lambda x: x[4])


def agregar_voces(salida, rutas, log=print, progreso=None):
    """Suma voces de otro idioma a la instalacion: <salida>/PoC Data/voces/<juego>/voice/<letra>. Es la misma carpeta que usa
    el juego (SONIDO > Agregar voces), y "Crear para Android" las lleva al telefono."""
    CANCELAR.clear()
    progreso = progreso or (lambda f, t="": None)
    if not exes_instalados(salida):
        log("ERROR: instala primero el juego en esa carpeta"); return False
    abierto = juego_abierto(salida)
    if abierto:
        log("ERROR: cierra el juego (%s) y vuelve a intentarlo" % abierto); return False
    res = os.path.join(salida, "PoC Data", "resources")
    raiz = os.path.join(salida, "PoC Data", "voces")
    nuevo = raiz + ".nuevo"
    bien, total = True, sum(os.path.getsize(r) for r in rutas) or 1
    hecho = 0
    for ruta in rutas:
        quien = os.path.join(os.path.basename(os.path.dirname(ruta)), os.path.basename(ruta))
        tam = os.path.getsize(ruta)
        try:
            with open(ruta, "rb") as fh:
                filas = _indice_voces(fh, tam)
                if not filas:
                    log("ERROR: %s no es un Voice.dat de Power of Chaos" % quien); bien = False; continue
                if filas[-1][4] + min(filas[-1][5:7]) > tam:
                    log("ERROR: %s esta cortado: copialo de nuevo" % quien); bien = False; continue
                faltan = {(f[0], f[1]) for f in filas}
                for juego, letra in sorted(faltan):
                    if not os.path.isdir(os.path.join(res, juego)):
                        log("  %s no esta instalado: sus voces no se agregan" % NOMBRE_EXE[juego]); faltan = faltan - {(juego, letra)}
                    elif os.path.isdir(os.path.join(res, juego, "voice", letra, "stream")):
                        log("  %s ya tiene las voces en %s" % (NOMBRE_EXE[juego], NOMBRES_VOZ[letra])); faltan = faltan - {(juego, letra)}
                filas = [f for f in filas if f[:2] in faltan]
                if sum(f[5] for f in filas) + (100 << 20) > shutil.disk_usage(salida).free:
                    log("ERROR: no hay espacio libre para las voces"); return False
                shutil.rmtree(nuevo, ignore_errors=True)
                for i, (juego, letra, tipo, archivo, pos, largo, comp) in enumerate(filas):
                    if CANCELAR.is_set():
                        log("  Cancelado."); return False
                    fh.seek(pos)
                    datos = fh.read(comp)
                    if comp != largo:
                        if AQUI not in sys.path:
                            sys.path.insert(0, AQUI)
                        from pocextract.lzss import decompress
                        datos = decompress(datos, largo)
                    if len(datos) != largo:
                        raise ValueError("sonido incompleto")
                    d = os.path.join(nuevo, juego, "voice", letra, tipo)
                    os.makedirs(d, exist_ok=True)
                    with open(os.path.join(d, archivo), "wb") as out:
                        out.write(datos)
                    progreso(min(0.99, (hecho + tam * (i + 1) / len(filas)) / total))
            # Recien ahora se cambia la carpeta de verdad: un corte a medias no deja voces incompletas.
            for juego, letra in sorted(faltan):
                destino = os.path.join(raiz, juego, "voice", letra)
                shutil.rmtree(destino, ignore_errors=True)
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                os.replace(os.path.join(nuevo, juego, "voice", letra), destino)
                log("  %s: voces en %s agregadas (%d sonidos)" % (NOMBRE_EXE[juego], NOMBRES_VOZ[letra], sum(f[:2] == (juego, letra) for f in filas)))
        except (OSError, ValueError, IndexError) as e:
            log("ERROR: no se pudieron sacar las voces de %s (%s)" % (quien, e)); bien = False
        finally:
            shutil.rmtree(nuevo, ignore_errors=True)
            hecho += tam
    if bien:
        log("Listo. El idioma de las voces se elige en el juego: MAS OPCIONES > SONIDO.")
        progreso(1.0)
    return bien


CARPETA_ANDROID = "Para el telefono"
PAQUETE_ANDROID = "PowerOfChaosHD-telefono.pck"
APK_ANDROID = "PowerOfChaosHD.apk"
# El launcher que arma GitHub no trae el APK (se firma aparte): se baja de la misma version. Cambiar en cada una.
APK_URL = "https://github.com/navamuse/Power-of-Chaos-HD/releases/download/v0.5.2-beta/PowerOfChaosHD.apk"
APK_COMPLETO = "Power of Chaos HD.apk"   # con los juegos dentro; la app sin juegos es PowerOfChaosHD.apk
LLAVE_ANDROID = "llave_android.json"   # en PoC Data: propia de cada PC; sin ella no se puede actualizar encima


# --- un solo APK con los juegos dentro ----------------------------------------------------------------
# Android solo instala APK firmados. La llave de los APK publicados es privada y no viaja en el launcher, asi que
# cada PC crea la suya y vuelve a firmar (APK Signature Scheme v2, Android 7 o mas nuevo). Todo con la biblioteca
# estandar: sin Java ni Android Studio.
def _es_primo(n):
    for p in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113):
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2; r += 1
    for _ in range(40):
        x = pow(secrets.randbelow(n - 3) + 2, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _primo(bits):
    while True:
        n = secrets.randbits(bits) | (3 << (bits - 2)) | 1
        if n % 65537 != 1 and _es_primo(n):
            return n


def _der(tag, *partes):
    d = b"".join(partes)
    if len(d) < 128:
        return bytes([tag, len(d)]) + d
    l = len(d).to_bytes((len(d).bit_length() + 7) // 8, "big")
    return bytes([tag, 0x80 | len(l)]) + l + d


def _der_int(n):
    return _der(2, n.to_bytes(n.bit_length() // 8 + 1, "big"))


_RSA_SHA256 = _der(0x30, bytes.fromhex("06092a864886f70d01010b0500"))


def _firmar(llave, datos):
    """RSASSA-PKCS1-v1_5 con SHA-256."""
    k = (llave["n"].bit_length() + 7) // 8
    t = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(datos).digest()
    m = b"\0\1" + b"\xff" * (k - len(t) - 3) + b"\0" + t
    return pow(int.from_bytes(m, "big"), llave["d"], llave["n"]).to_bytes(k, "big")


def _llave_android(ruta):
    """La llave de este PC: la guardada, o una nueva. Lleva su certificado, que debe ser siempre el mismo."""
    try:
        with open(ruta, encoding="utf-8") as fh:
            j = json.load(fh)
        return {"n": int(j["n"], 16), "d": int(j["d"], 16), "cert": base64.b64decode(j["cert"]), "nueva": False}
    except FileNotFoundError:
        pass
    p, q = _primo(1024), _primo(1024)
    while p == q:
        q = _primo(1024)
    n = p * q
    llave = {"n": n, "d": pow(65537, -1, (p - 1) * (q - 1)), "nueva": True}
    nombre = _der(0x30, _der(0x31, _der(0x30, bytes.fromhex("0603550403"), _der(0x0c, b"Power of Chaos HD (personal)"))))
    tbs = _der(0x30, _der(0xa0, _der_int(2)), _der_int(secrets.randbits(63) | 1), _RSA_SHA256, nombre,
               _der(0x30, _der(0x17, b"200101000000Z"), _der(0x18, b"20700101000000Z")), nombre, _spki(llave))
    llave["cert"] = _der(0x30, tbs, _RSA_SHA256, _der(3, b"\0" + _firmar(llave, tbs)))
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta + ".tmp", "w", encoding="utf-8") as fh:
        json.dump({"aviso": "Llave privada de tu APK personal. Guardala y no la compartas.", "n": "%x" % n, "d": "%x" % llave["d"],
                   "cert": base64.b64encode(llave["cert"]).decode()}, fh)
    os.replace(ruta + ".tmp", ruta)
    return llave


def _spki(llave):
    return _der(0x30, _der(0x30, bytes.fromhex("06092a864886f70d0101010500")), _der(3, b"\0" + _der(0x30, _der_int(llave["n"]), _der_int(65537))))


def _lp(d):
    return struct.pack("<I", len(d)) + d


def _bloque_v2(llave, digest):
    alg = 0x0103   # RSASSA-PKCS1-v1_5, SHA-256 por trozos de 1 MB
    firmado = _lp(_lp(struct.pack("<I", alg) + _lp(digest))) + _lp(_lp(llave["cert"])) + _lp(b"")
    firmante = _lp(firmado) + _lp(_lp(struct.pack("<I", alg) + _lp(_firmar(llave, firmado)))) + _lp(_spki(llave))
    par = struct.pack("<I", 0x7109871a) + _lp(_lp(firmante))
    cuerpo = struct.pack("<Q", len(par)) + par
    tam = struct.pack("<Q", len(cuerpo) + 24)
    return tam + cuerpo + tam + b"APK Sig Block 42"


def apk_completo(apk, pck, destino, ruta_llave, progreso=None):
    """Copia `apk` metiendo dentro el paquete de juegos (sin comprimir: la app lo lee ahi mismo) y lo firma."""
    progreso = progreso or (lambda f: None)
    with open(apk, "rb") as fh:
        base = fh.read()
    fin = base.rindex(b"PK\5\6")
    cantidad, largo_dir, pos_dir = struct.unpack("<HII", base[fin + 10:fin + 20])
    filas, p, corte = [], pos_dir, pos_dir
    if base[pos_dir - 16:pos_dir] == b"APK Sig Block 42":   # se quita la firma original
        corte = pos_dir - struct.unpack("<Q", base[pos_dir - 24:pos_dir - 16])[0] - 8
    for _ in range(cantidad):
        n, e, c = struct.unpack("<HHH", base[p + 28:p + 34])
        largo = 46 + n + e + c
        nombre = base[p + 46:p + 46 + n].decode("utf-8")
        filas.append((nombre, struct.unpack("<I", base[p + 42:p + 46])[0], base[p:p + largo]))
        p += largo
    # La firma antigua (META-INF) va al final del archivo: se corta. Nada mas cambia de sitio.
    firma = [f for f in filas if f[0].upper().startswith("META-INF/") and f[0].upper().endswith((".SF", ".RSA", "MANIFEST.MF"))]
    filas = [f for f in filas if f not in firma]
    if firma:
        corte = min(corte, min(f[1] for f in firma))
        if any(f[1] >= corte for f in filas):
            raise ValueError("el APK de base tiene otro orden")
    tam = os.path.getsize(pck)
    if tam + corte > 3900 * 1024 * 1024:
        raise ValueError("los juegos no caben en un solo APK")
    parte, central, hecho = destino + ".part", [f[2] for f in filas], 0
    try:
        with open(parte, "w+b") as out:
            out.write(base[:corte])
            for nombre, origen in (("assets/bundled_data.completo", None), ("assets/bundled_data.pck", pck)):
                cab, nb = out.tell(), nombre.encode()
                relleno = (-(cab + 30 + len(nb) + 6)) % 4096   # el contenido empieza en un multiplo de 4096
                extra = struct.pack("<HHH", 0xD935, 2 + relleno, 4096) + b"\0" * relleno
                total = tam if origen else 1
                def cabecera(crc):
                    return struct.pack("<HHHHHIIIHH", 20, 0x800, 0, 0, 0x5821, crc, total, total, len(nb), len(extra))
                out.write(b"PK\3\4" + cabecera(0) + nb + extra)
                crc = 0
                if origen:
                    with open(origen, "rb") as fh:
                        while True:
                            d = fh.read(4 << 20)
                            if not d:
                                break
                            if CANCELAR.is_set():
                                raise InterruptedError
                            crc = zlib.crc32(d, crc); out.write(d)
                            hecho += len(d); progreso(0.6 * hecho / tam)
                else:
                    crc = zlib.crc32(b"1"); out.write(b"1")
                aqui = out.tell()
                out.seek(cab + 4); out.write(cabecera(crc)); out.seek(aqui)
                central.append(b"PK\1\2" + struct.pack("<H", 20) + cabecera(crc)[:-2] + struct.pack("<HHHHII", 0, 0, 0, 0, 0, cab) + nb)
            datos_fin = out.tell()
            directorio = b"".join(central)
            cierre = lambda pos: b"PK\5\6" + struct.pack("<HHHHIIH", 0, 0, len(central), len(central), len(directorio), pos, 0)
            # Resumen por trozos de 1 MB de las tres partes; el cierre se firma como si el directorio empezara donde va el bloque.
            trozos = []
            sumar = lambda d: trozos.append(hashlib.sha256(b"\xa5" + struct.pack("<I", len(d)) + d).digest())
            out.seek(0)
            leido = 0
            while leido < datos_fin:
                d = out.read(min(1 << 20, datos_fin - leido))
                if CANCELAR.is_set():
                    raise InterruptedError
                leido += len(d); sumar(d); progreso(0.6 + 0.35 * leido / datos_fin)
            for d in (directorio, cierre(datos_fin)):
                for i in range(0, len(d), 1 << 20):
                    sumar(d[i:i + (1 << 20)])
            digest = hashlib.sha256(b"\x5a" + struct.pack("<I", len(trozos)) + b"".join(trozos)).digest()
            llave = _llave_android(ruta_llave)
            bloque = _bloque_v2(llave, digest)
            out.seek(datos_fin)
            out.write(bloque + directorio + cierre(datos_fin + len(bloque)))
        os.replace(parte, destino)
    finally:
        if os.path.exists(parte):
            os.remove(parte)
    progreso(1.0)
    return llave["nueva"]


def _es_apk(ruta):
    try:
        with open(ruta, "rb") as fh:
            return os.path.getsize(ruta) > 20 << 20 and fh.read(4) == b"PK\3\4"
    except OSError:
        return False


def apk_base(salida, log):
    """La app sin juegos: la que viene con el launcher, o la publicada en GitHub. None si no se consigue."""
    apk = os.path.join(AQUI, "android", APK_ANDROID)
    if _es_apk(apk):
        return apk
    apk = os.path.join(salida, "PoC Data", "temp", APK_ANDROID)
    log("Descargando la app de Android desde GitHub (unos 30 MB)...")
    try:
        import urllib.request
        os.makedirs(os.path.dirname(apk), exist_ok=True)
        with urllib.request.urlopen(APK_URL, timeout=30) as r, open(apk, "wb") as fh:
            shutil.copyfileobj(r, fh, 1 << 20)
        if _es_apk(apk):
            return apk
        log("ERROR: la descarga de la app llego incompleta")
    except Exception as e:
        log("ERROR: no se pudo descargar la app (%s)" % e)
    return None


def crear_android(salida, log=print, progreso=None, completo=True):
    """Paquete para la version de Android: lo arma el propio juego (--export-android) con los datos ya instalados.
    completo=True: un solo APK con los juegos dentro. False: el .pck y el APK por separado.
    Queda en <salida>/Para el telefono. Lleva material del juego: solo uso personal."""
    CANCELAR.clear()
    progreso = progreso or (lambda f, t="": None)
    if not exes_instalados(salida):
        log("ERROR: instala primero el juego en esa carpeta"); return False
    abierto = juego_abierto(salida)
    if abierto:
        log("ERROR: cierra el juego (%s) y vuelve a intentarlo" % abierto); return False
    # Un juego mas viejo que este launcher no sabe crear el paquete: se abriria sin hacer nada.
    # (No se compara con el del launcher: el juego puede ser mas nuevo, si se actualizo aparte.)
    try:
        with open(os.path.join(salida, NOMBRE_JUEGO + ".pck"), "rb") as fh:
            sabe = b"core/android_export" in fh.read()
    except OSError:
        sabe = False
    if not sabe:
        log("ERROR: el juego instalado es de una version anterior. Pulsa ACTUALIZAR y despues crea el paquete"); return False
    libre = shutil.disk_usage(salida).free / 1024 ** 3
    if libre < 3:
        log("ERROR: hacen falta unos 3 GB libres (hay %.1f GB)" % libre); return False
    apk = apk_base(salida, log)
    if apk is None and completo:
        log("Descargala a mano (%s), ponla en la carpeta \"android\" del launcher y repite." % APK_URL)
        return False
    dest = os.path.join(salida, CARPETA_ANDROID)
    os.makedirs(dest, exist_ok=True)
    pck = os.path.join(dest, PAQUETE_ANDROID)
    avance = pck + ".progreso"
    def quitar(*rutas):
        for r in rutas:
            try:
                os.remove(r)
            except OSError:
                pass
    quitar(avance, pck + ".part")
    log("Creando el paquete para el telefono. Se abre una ventana del juego con el avance: no la cierres.")
    proc = subprocess.Popen([os.path.join(salida, GAME_EXE), "--", "--export-android=" + pck], cwd=salida,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ultimo = ""
    while True:
        vivo = proc.poll() is None
        try:
            with open(avance, encoding="utf-8") as fh:
                ultimo = fh.read().strip() or ultimo
        except (OSError, UnicodeDecodeError):
            pass
        if ultimo.isdigit():
            progreso(min(0.99, int(ultimo) / 100.0) * (0.85 if completo else 1.0))
        if not vivo:
            break
        if CANCELAR.is_set():
            proc.kill(); proc.wait()
            break
        time.sleep(0.4)
    quitar(avance)
    if CANCELAR.is_set() or proc.returncode != 0 or not ultimo.startswith("fin bien"):
        quitar(pck + ".part")
        shutil.rmtree(os.path.join(salida, "PoC Data", "temp", "android"), ignore_errors=True)
        log("  Cancelado." if CANCELAR.is_set() else "ERROR: el juego no pudo crear el paquete (codigo %s, %s)" % (proc.returncode, ultimo or "sin avance"))
        return False
    log("  paquete listo: %s (%d MB, %s archivos)" % (PAQUETE_ANDROID, os.path.getsize(pck) >> 20, ultimo.split()[2]))
    if completo:
        log("Metiendo los juegos en el APK y firmandolo...")
        final = os.path.join(dest, APK_COMPLETO)
        try:
            nueva = apk_completo(apk, pck, final, os.path.join(salida, "PoC Data", LLAVE_ANDROID), lambda f: progreso(0.85 + 0.14 * f))
        except InterruptedError:
            log("  Cancelado."); return False
        except (OSError, ValueError, KeyError) as e:
            log("ERROR: no se pudo crear el APK (%s). El paquete .pck quedo en la carpeta \"%s\"" % (e, CARPETA_ANDROID)); return False
        quitar(pck, os.path.join(dest, APK_ANDROID), os.path.join(dest, "PowerOfChaosHD-con-mis-juegos.apk"))   # el ultimo: nombre anterior
        log("  listo: %s (%d MB)" % (APK_COMPLETO, os.path.getsize(final) >> 20))
        if nueva:
            log("  Se creo la llave de tu APK en PoC Data/%s: si la borras, el proximo no se podra instalar encima." % LLAVE_ANDROID)
        log("Copia ese APK al telefono e instalalo: ya trae tus juegos.")
        log("El APK lleva tus juegos: es solo para ti, no lo compartas.")
        progreso(1.0)
        return True
    if apk:
        shutil.copyfile(apk, os.path.join(dest, APK_ANDROID))
        log("  aplicacion copiada: " + APK_ANDROID)
    log("Copia al telefono los archivos de la carpeta \"%s\", instala el APK y, dentro del juego, elige el .pck." % CARPETA_ANDROID)
    log("El .pck lleva tus juegos: es solo para ti, no lo compartas.")
    progreso(1.0)
    return True


def ejecutar(juego, salida, etapas, fuentes="", log=print, realesrgan="", limite=0, descargar=True, claro=False,
             referencia="", progreso=None, voice="", idioma_texto="spa", reparar=False, rapido=False):
    """progreso(fraccion 0..1, texto) se llama mientras trabaja; CANCELAR.set() detiene (kill del proceso hijo)."""
    global _FR
    CANCELAR.clear()
    progreso = progreso or (lambda f, t="": None)
    os.makedirs(salida, exist_ok=True)
    manif = os.path.join(salida, "importado.json")
    datos = json.load(open(manif, encoding="utf-8")) if os.path.exists(manif) else {}
    datos.setdefault("etapas", {})
    abierto = juego_abierto(salida)
    if abierto:
        log("  ERROR: cierra %s antes de instalar o actualizar" % abierto)
        progreso(0.0, "err:comprobar|cierra el juego antes de instalar o actualizar")
        return False
    juegos = detectar_juegos(juego)
    if juegos:
        log("Juegos encontrados: " + ", ".join(NOMBRE_EXE[j] for j in juegos))
    c = {"juego": juego, "juegos": juegos, "salida": salida, "fuentes": fuentes, "datos": datos, "log": log,
         "realesrgan": realesrgan, "limite": limite, "descargar": descargar, "claro": claro, "referencia": referencia,
         "rapido": rapido,
         "voice": voice, "idioma_texto": idioma_texto, "reparar": reparar}
    marcar_antiguas(c)
    if reparar:
        log("[verificando]")
        progreso(0.0, "verificando")
        try:
            etapas, _inf = verificar_instalacion(c)
        except Exception as e:
            log("  ERROR: %s" % e)
            progreso(0.0, "err:comprobar|" + str(e)[-300:])
            return False
    # la etapa 1 siempre corre: las demas necesitan saber donde esta Data.dat
    etapas = set(etapas)
    if (5 in etapas or 7 in etapas) and not os.path.isdir(os.path.join(salida, "cartas_hd")):
        etapas.add(4)
    if etapas & {4, 5, 7}:   # las cartas necesitan cartas.json y las fuentes
        if not os.path.exists(os.path.join(salida, "cartas.json")):
            etapas.add(2)
        if not os.path.isdir(os.path.join(salida, "fuentes")):
            etapas.add(3)
    etapas.add(8)   # voz y ajustes: siempre (rapido)
    etapas.add(9)   # Joey HD: datos del port (se salta si ya estan convertidos)
    orden = sorted(etapas | {1})
    total = float(sum(PESOS[n] for n in orden))
    hecho = 0.0
    for n in orden:
        log("[%d] %s" % (n, ETAPAS[n]))
        progreso(hecho / total, ETAPAS[n])
        _FR = lambda f, n=n, h=hecho: progreso((h + PESOS[n] * f) / total, ETAPAS[n])
        t0 = time.time()
        try:
            FUNCS[n](c)
            datos["etapas"][ETAPAS[n]] = {"ok": True, "segundos": round(time.time() - t0, 1)}
            progreso((hecho + PESOS[n]) / total, "ok:" + ETAPAS[n])
        except Cancelado:
            log("  Cancelado. Lo ya hecho se conserva; al volver a iniciar continua.")
            json.dump(datos, open(manif, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            return False
        except Exception as e:
            datos["etapas"][ETAPAS[n]] = {"ok": False, "error": str(e)}
            log("  ERROR: %s" % e)
            progreso(hecho / total, "err:" + ETAPAS[n] + "|" + str(e)[-300:])
            json.dump(datos, open(manif, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            return False
        hecho += PESOS[n]
        if CANCELAR.is_set():
            log("  Cancelado.")
            json.dump(datos, open(manif, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            return False
    problemas = []
    if not limite and not reparar and set(orden) & {4, 5, 6}:
        try:
            problemas = revision_final(c, set(orden))
        except Exception as e:
            log("  (no pude hacer la revision final: %s)" % e)
    datos["revision_final"] = problemas or "ok"
    json.dump(datos, open(manif, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if problemas:
        progreso(1.0, "aviso:" + "; ".join(problemas)[:400])
    progreso(1.0, "listo")
    log("Listo. Resumen en " + manif)
    return True


# ---------------------------------------------------------------- ventana
TXT = {
    "es": {
        "idioma": "Idioma del launcher", "sub": "Prepara Yugi, Kaiba y Joey en HD a partir de TUS juegos. Tarda varias horas y se hace una sola vez.",
        "p1": "Herramientas", "p2": "Tus archivos del juego", "p3": "Qué crear", "p4": "Instalar en",
        "re": "Escalado HD: Real-CUGAN + xBRZ", "cugan_baja": "se descarga al instalar (~46 MB)", "py": "Python: Pillow · NumPy · OpenCV",
        "ok": "instalado", "falta": "no instalado", "buscando": "buscando...", "instalando": "instalando...",
        "b_inst": "Instalar", "ex": "Examinar...", "cambiar": "Cambiar...",
        "data": "Carpeta de los juegos", "encontrados": "encontrados: ", "sin_juegos": "no hay juegos de Power of Chaos en esa carpeta", "voice": "Voice.dat", "voice_nota": "(solo versión español o inglés)", "voice2": "Voice.dat adicional (opcional)", "b_voces": "Agregar voces…", "vz_ok": "Voces listas: elige el idioma en el juego, en MÁS OPCIONES > SONIDO", "vz_pick": "Elige uno o más Voice.dat (cada uno es de un juego y un idioma)", "b_rep": "Verificar y reparar", "aviso": "Terminó, pero la revisión final encontró problemas. Pulsa \"Verificar y reparar\" para arreglarlos.", "rep_nada": "No hay una instalación en esa carpeta para verificar", "voz_igual": "Los dos Voice.dat son del mismo idioma: elige uno español y otro inglés", "falta_voz": "Elige al menos un Voice.dat", "texto": "Texto por defecto",
        "c_cartas": "Cartas HD y cartas base", "c_cartas_s": "777 cartas escaladas con IA",
        "c_clas": "Cartas clásicas", "c_clas_s": "formato del anime",
        "c_ui": "Interfaz HD", "c_ui_s": "~7.000 imágenes de los 3 juegos · varias horas",
        "c_glos": "Glosario de verificación", "c_glos_s": "hojas PNG para comparar",
        "rapido": "Modo rápido de la IA (más rápido, pero carga más la tarjeta gráfica; si el PC se traba, desmárcalo)",
        "paleta": "Paleta de las cartas clásicas", "oscura": "Oscura", "clara": "Clara",
        "desc": "Descargar e instalar lo que falte al iniciar (el escalador HD es Real-CUGAN; sin el, las imagenes quedan mas borrosas · espacio necesario: ~9 GB con todo marcado)",
        "poco_espacio": "En ese disco quedan %.1f GB libres y la instalacion completa necesita cerca de 9 GB. ¿Instalar de todos modos?",
        "actualizar": "ACTUALIZAR", "prev": "Esta carpeta ya tiene el juego instalado. ACTUALIZAR pone el juego nuevo y rehace solo las imágenes que cambiaron; las viejas se borran al terminar. Tus partidas no se tocan.",
        "nota": "Los archivos del juego solo se leen: no se modifican ni se suben a ninguna parte. La carpeta generada contiene material del juego: es para tu uso personal; no la compartas ni la subas.",
        "b_and": "Crear para Android", "and_ok": "Listo: copia al teléfono los archivos de la carpeta que se abrió",
        "and_q": "¿Crear un solo APK con tus juegos dentro? (recomendado)\n\nSÍ: un APK listo para instalar y jugar.\nNO: la app y los juegos (.pck) por separado. Sirve si ya usas la app publicada: así se actualiza sin perder tus partidas.\n\nSe usan los juegos ya instalados en esta carpeta, con las voces que hayas agregado. Tarda varios minutos y necesita unos 3 GB libres. Se abrirá una ventana del juego con el avance: no la cierres.\n\nLleva tus juegos: es solo para ti, no lo compartas.",
        "and_q2": "El juego todavía no está instalado en esta carpeta, así que se hará todo seguido: primero se instala en HD (con los 3 juegos, cerca de una hora con una RTX 2060, y unos 12 GB libres) y después se crea lo del teléfono. Puedes dejarlo trabajando.\n\n¿Crear al final un solo APK con tus juegos dentro? (recomendado)\n\nSÍ: un APK listo para instalar y jugar.\nNO: la app y los juegos (.pck) por separado.\n\nLleva tus juegos: es solo para ti, no lo compartas.",
        "tiempo": "Tiempo:", "inicio": "INSTALAR", "jugar": "JUGAR", "onedrive_q": "La carpeta de destino esta dentro de OneDrive: se sincronizaran miles de imagenes (varios GB) con la nube y el equipo puede ir lento.\n\n¿Usarla de todos modos? (Elige No para cambiarla; se recomienda una carpeta como C:\\JOEY HD.)", "b_borrar": "Borrar herramientas (%s MB)", "borrar_q": "¿Borrar las herramientas descargadas por el launcher (Real-ESRGAN y fuentes libres)?\n\nLiberas unos %s MB. El juego y sus datos NO se tocan. Si vuelves a instalar o repetir las cartas, se descargarán de nuevo.", "borrado": "Herramientas borradas (%s MB liberados)", "cancelar": "Cancelar", "cancelando": "Cancelando...", "listo": "Listo", "et_ok": "listo", "et_mal": "falló", "error": "Terminó con errores (mira el registro)",
        "falta_data": "Elige la carpeta donde están tus juegos (Yugi, Kaiba y/o Joey)", "voz_mala": "Ese Voice.dat no es el español ni el inglés: elige otro o déjalo vacío",
        "voz_ok": "reconocido: ", "ver_log": "Ver registro ▸", "ocultar_log": "Ocultar registro ▾",
        "et": {1: "Comprobar", 2: "Tablas", 3: "Fuentes", 4: "Cartas HD", 5: "Clásicas", 6: "Interfaz", 7: "Glosario", 8: "Voz y ajustes", 9: "Datos del juego"}},
    "en": {
        "idioma": "Launcher language", "sub": "Builds Yugi, Kaiba and Joey in HD from YOUR own games. This takes several hours and runs once.",
        "p1": "Tools", "p2": "Your game files", "p3": "What to build", "p4": "Install to",
        "re": "HD upscaling: Real-CUGAN + xBRZ", "cugan_baja": "downloaded during install (~46 MB)", "py": "Python: Pillow · NumPy · OpenCV",
        "ok": "installed", "falta": "not installed", "buscando": "searching...", "instalando": "installing...",
        "b_inst": "Install", "ex": "Browse...", "cambiar": "Change...",
        "data": "Games folder", "encontrados": "found: ", "sin_juegos": "no Power of Chaos games in that folder", "voice": "Voice.dat", "voice_nota": "(Spanish or English version only)", "voice2": "Extra Voice.dat (optional)", "b_voces": "Add voices…", "vz_ok": "Voices ready: pick the language in the game, MORE OPTIONS > SOUND", "vz_pick": "Choose one or more Voice.dat files (each one is for one game and language)", "b_rep": "Verify and repair", "aviso": "Finished, but the final check found problems. Press \"Verify and repair\" to fix them.", "rep_nada": "There is no installation in that folder to verify", "voz_igual": "Both Voice.dat files are the same language: pick one Spanish and one English", "falta_voz": "Pick at least one Voice.dat", "texto": "Default text",
        "c_cartas": "HD cards and base cards", "c_cartas_s": "777 cards upscaled with AI",
        "c_clas": "Classic cards", "c_clas_s": "anime style",
        "c_ui": "HD interface", "c_ui_s": "~7,000 images from the 3 games · several hours",
        "c_glos": "Verification glossary", "c_glos_s": "PNG sheets to compare",
        "rapido": "Fast AI mode (faster, but loads the graphics card more; untick it if the PC freezes)",
        "paleta": "Classic cards palette", "oscura": "Dark", "clara": "Light",
        "desc": "Download and install what is missing on start (the HD upscaler is Real-CUGAN; without it, images look blurrier · space needed: ~9 GB with everything ticked)",
        "poco_espacio": "That drive has %.1f GB free and the full install needs about 9 GB. Install anyway?",
        "actualizar": "UPDATE", "prev": "The game is already installed in this folder. UPDATE installs the new game and rebuilds only the images that changed; the old ones are deleted at the end. Your saves are not touched.",
        "nota": "The game files are only read: never changed or uploaded anywhere. The generated folder contains game material: for your own use only; do not share or upload it.",
        "b_and": "Create for Android", "and_ok": "Done: copy the files in the folder that just opened to your phone",
        "and_q": "Create a single APK with your games inside? (recommended)\n\nYES: one APK, ready to install and play.\nNO: the app and the games (.pck) as separate files. Use this if you already have the published app: it updates without losing your saves.\n\nIt uses the games already installed in this folder, with any voices you added, takes several minutes and needs about 3 GB free. A game window will open showing the progress: do not close it.\n\nIt contains your games: it is for you only, do not share it.",
        "and_q2": "The game is not installed in this folder yet, so everything will be done in one go: first the HD install (all 3 games: about an hour on an RTX 2060, and about 12 GB free) and then the phone files. You can leave it working.\n\nCreate a single APK with your games inside at the end? (recommended)\n\nYES: one APK, ready to install and play.\nNO: the app and the games (.pck) as separate files.\n\nIt contains your games: it is for you only, do not share it.",
        "tiempo": "Time:", "inicio": "INSTALL", "jugar": "PLAY", "onedrive_q": "The destination folder is inside OneDrive: thousands of images (several GB) will sync to the cloud and the PC may slow down.\n\nUse it anyway? (Choose No to change it; a folder like C:\\JOEY HD is recommended.)", "b_borrar": "Delete tools (%s MB)", "borrar_q": "Delete the tools the launcher downloaded (Real-ESRGAN and free fonts)?\n\nThis frees about %s MB. The game and its data are NOT touched. If you install again or redo the cards, they will be downloaded again.", "borrado": "Tools deleted (%s MB freed)", "cancelar": "Cancel", "cancelando": "Cancelling...", "listo": "Done", "et_ok": "done", "et_mal": "failed", "error": "Finished with errors (see the log)",
        "falta_data": "Pick the folder that holds your games (Yugi, Kaiba and/or Joey)", "voz_mala": "That Voice.dat is neither the Spanish nor the English one: pick another or leave it empty",
        "voz_ok": "recognised: ", "ver_log": "Show log ▸", "ocultar_log": "Hide log ▾",
        "et": {1: "Check", 2: "Tables", 3: "Fonts", 4: "HD cards", 5: "Classic", 6: "Interface", 7: "Glossary", 8: "Voice & settings", 9: "Game data"}},
}
# Mensajes del registro en ingles: el trabajo los escribe en espanol y la ventana los traduce al mostrarlos. {} = dato.
REGISTRO_EN = [
    ('cierra el juego antes de instalar o actualizar',
     'close the game before installing or updating'),
    ('cartas.json: {} cartas',
     'cartas.json: {} cards'),
    ('{} fuentes listas',
     '{} fonts ready'),
    ('buscando un Real-ESRGAN ya instalado en este equipo...',
     'looking for a Real-ESRGAN already installed on this PC...'),
    ('descargando Real-ESRGAN (~50 MB) de {}',
     'downloading Real-ESRGAN (~50 MB) from {}'),
    ('descargando Real-CUGAN de {}',
     'downloading Real-CUGAN from {}'),
    ('Real-ESRGAN listo (sha256 {}...)',
     'Real-ESRGAN ready (sha256 {}...)'),
    ('Real-CUGAN listo (sha256 {}...)',
     'Real-CUGAN ready (sha256 {}...)'),
    ('{}: reemplazada por la nueva; la vieja se borro',
     '{}: replaced by the new one; the old one was deleted'),
    ('escalando cartas...',
     'upscaling cards...'),
    ('juego copiado: {} ({} archivos)',
     'game copied: {} ({} files)'),
    ('texto por defecto: {}',
     'default text: {}'),
    ('interfaz_hd: {} imagenes',
     'interfaz_hd: {} images'),
    ('PoC Data listo; graficos HD en la carpeta de instalacion',
     'PoC Data ready; HD graphics in the install folder'),
    ('[revision final]',
     '[final check]'),
    ('Descargando la app de Android desde GitHub (unos 30 MB)...',
     'Downloading the Android app from GitHub (about 30 MB)...'),
    ('Creando el paquete para el telefono. Se abre una ventana del juego con el avance: no la cierres.',
     'Creating the package for the phone. A game window opens with the progress: do not close it.'),
    ('paquete listo: {} ({} MB, {} archivos)',
     'package ready: {} ({} MB, {} files)'),
    ('Copia al telefono los archivos de la carpeta "{}", instala el APK y, dentro del juego, elige el .pck.',
     'Copy the files in the "{}" folder to your phone, install the APK and pick the .pck inside the game.'),
    ('El .pck lleva tus juegos: es solo para ti, no lo compartas.',
     'The .pck contains your games: it is for you only, do not share it.'),
    ('Listo. Resumen en {}',
     'Done. Summary in {}'),
    ('{}: Data.dat correcto ({} MB)',
     '{}: Data.dat is correct ({} MB)'),
    ("Faltan las fuentes de las cartas (tipografias de Yu-Gi-Oh!, no se distribuyen) y no pude bajar las libres de respaldo: {}. {}",
     "The card fonts are missing (the Yu-Gi-Oh! typefaces are not distributed) and the free ones could not be downloaded: {}. Copy them to the 'fuentes' folder next to the launcher, or connect to the internet and try again."),
    ("el APK de base tiene otro orden", "the base APK has a different layout"),
    ("sonido incompleto", "incomplete sound"),
    ('{} fuentes originales no estaban: uso Crimson Text (libre) en su lugar; las cartas se ven parecidas, no iguales',
     '{} original fonts were not there: using Crimson Text (free) instead; cards look similar, not identical'),
    ('instalando paquetes de Python: {}',
     'installing Python packages: {}'),
    ('uso el que ya tienes: {}',
     'using the one you already have: {}'),
    ('Sistema no soportado para descargar Real-ESRGAN',
     'This system is not supported for downloading Real-ESRGAN'),
    ('El zip de Real-ESRGAN no trae {}',
     'The Real-ESRGAN zip does not contain {}'),
    ('sin Real-CUGAN disponible: se conservan las cartas que ya tenias',
     'Real-CUGAN not available: keeping the cards you already had'),
    ('sin Real-CUGAN disponible: se conserva la interfaz que ya tenias',
     'Real-CUGAN not available: keeping the interface you already had'),
    ('las cartas ya son de esta version: no se rehacen',
     'the cards are already from this version: not rebuilt'),
    ('las cartas clasicas ya son de esta version: no se rehacen',
     'the classic cards are already from this version: not rebuilt'),
    ('la interfaz ya es de esta version: no se rehace',
     'the interface is already from this version: not rebuilt'),
    ('aviso: sin Real-ESRGAN las cartas salen con escalado normal (mas borrosas)',
     'note: without Real-ESRGAN the cards use normal scaling (blurrier)'),
    ('texto/base: {}',
     'text/base: {}'),
    ('Faltan las cartas HD: corre antes la etapa 4',
     'The HD cards are missing: run step 4 first'),
    ('las cartas no cambiaron: se deja el glosario que hay',
     'the cards did not change: keeping the current glossary'),
    ("(no hay carpeta 'juego' junto al launcher: solo se preparan los datos)",
     "(there is no 'juego' folder next to the launcher: only the data is prepared)"),
    ('voz {} lista',
     'voice {} ready'),
    ('la interfaz es de una version anterior: se rehace aparte y al terminar reemplaza a la vieja',
     'the interface is from an older version: it is rebuilt separately and replaces the old one at the end'),
    ('{}: revisando la interfaz que ya tienes (solo se hace lo que falte)...',
     '{}: checking the interface you already have (only what is missing is done)...'),
    ('{}: escalando la interfaz (puede tardar mucho con IA)...',
     '{}: upscaling the interface (this can take long with AI)...'),
    ('los datos del juego son de una version anterior: se convierten de nuevo',
     'the game data is from an older version: converting it again'),
    ('{}: convirtiendo el juego para el port (unos minutos)...',
     '{}: converting the game for the port (a few minutes)...'),
    ('(etapa pendiente: {})',
     '(pending step: {})'),
    ('{}: {} bien, {} danadas (borradas)',
     '{}: {} good, {} damaged (deleted)'),
    ('{}: {} bien, {} danadas',
     '{}: {} good, {} damaged'),
    ('se revisara/rehara: {} (la interfaz solo escala lo que falte)',
     'will check/rebuild: {} (the interface only upscales what is missing)'),
    ('se revisara/rehara: {}',
     'will check/rebuild: {}'),
    ('faltan los ejecutables de los juegos',
     'the game executables are missing'),
    ('{} imagenes danadas',
     '{} damaged images'),
    ('faltan {} de {}',
     '{} of {} missing'),
    ('AVISO: {}',
     'WARNING: {}'),
    ("Usa 'Verificar y reparar' para regenerar lo que falta.",
     "Use 'Verify and repair' to rebuild what is missing."),
    ('Todo en orden: cartas, clasicas e interfaz completas y sin imagenes danadas.',
     'All good: cards, classic cards and interface are complete, with no damaged images.'),
    ('ERROR: instala primero el juego en esa carpeta',
     'ERROR: install the game in that folder first'),
    ('ERROR: cierra el juego ({}) y vuelve a intentarlo',
     'ERROR: close the game ({}) and try again'),
    ('Listo. El idioma de las voces se elige en el juego: MAS OPCIONES > SONIDO.',
     'Done. Pick the voice language in the game: MORE OPTIONS > SOUND.'),
    ('ERROR: la descarga de la app llego incompleta',
     'ERROR: the app download was incomplete'),
    ('ERROR: el juego instalado es de una version anterior. Pulsa ACTUALIZAR y despues crea el paquete',
     'ERROR: the installed game is from an older version. Press UPDATE and then create the package'),
    ('ERROR: hacen falta unos 3 GB libres (hay {} GB)',
     'ERROR: about 3 GB of free space are needed ({} GB available)'),
    ('Descargala a mano ({}), ponla en la carpeta "android" del launcher y repite.',
     'Download it by hand ({}), put it in the launcher\'s "android" folder and try again.'),
    ('ERROR: el juego no pudo crear el paquete (codigo {}, {})',
     'ERROR: the game could not create the package (code {}, {})'),
    ('Metiendo los juegos en el APK y firmandolo...',
     'Putting the games into the APK and signing it...'),
    ('Copia ese APK al telefono e instalalo: ya trae tus juegos.',
     'Copy that APK to your phone and install it: your games are already inside.'),
    ('El APK lleva tus juegos: es solo para ti, no lo compartas.',
     'The APK contains your games: it is for you only, do not share it.'),
    ('aplicacion copiada: {}',
     'app copied: {}'),
    ('ERROR: cierra {} antes de instalar o actualizar',
     'ERROR: close {} before installing or updating'),
    ('Juegos encontrados: {}',
     'Games found: {}'),
    ('[verificando]',
     '[verifying]'),
    ('aviso: falta {}',
     'note: missing {}'),
    ('Data.dat no tiene la cabecera KCEJYUGI: no es el archivo del juego ({}).',
     'Data.dat does not have the KCEJYUGI header: it is not the game file ({}).'),
    ('no pude escribir {} ({})',
     'could not write {} ({})'),
    ('pip no pudo instalar {}: {}',
     'pip could not install {}: {}'),
    ('no pude descargar Real-CUGAN ({}); uso Real-ESRGAN',
     'could not download Real-CUGAN ({}); using Real-ESRGAN'),
    ('no pude descargar Real-ESRGAN ({}); sigo con escalado normal',
     'could not download Real-ESRGAN ({}); continuing with normal scaling'),
    ('No se pudo reemplazar {}: cierra el juego y las carpetas abiertas, y pulsa ACTUALIZAR de nuevo (lo ya hecho se conserva)',
     'Could not replace {}: close the game and any open folders, and press UPDATE again (finished work is kept)'),
    ('No se pudo reemplazar {}: cierra el juego y pulsa ACTUALIZAR de nuevo (lo ya hecho se conserva)',
     'Could not replace {}: close the game and press UPDATE again (finished work is kept)'),
    ('No se pudo reemplazar {}: cierra el juego y pulsa ACTUALIZAR de nuevo',
     'Could not replace {}: close the game and press UPDATE again'),
    ('la IA fallo (¿sin GPU con Vulkan?): {}',
     'the AI failed (no Vulkan GPU?): {}'),
    ('la IA fallo ({}); repito con escalado normal',
     'the AI failed ({}); trying again with normal scaling'),
    ('la IA fallo ({}): se conserva la interfaz que ya tenias',
     'the AI failed ({}): keeping the interface you already had'),
    ('repito con escalado normal',
     'trying again with normal scaling'),
    ('se conservan las cartas que ya tenias',
     'keeping the cards you already had'),
    ('Voice.dat no reconocido: solo se admite el de la version espanola (89 MB) o la inglesa (145 MB)',
     'Voice.dat not recognised: only the Spanish (89 MB) or English (145 MB) version is accepted'),
    ('Falta {} en la carpeta de {}: el motor del port necesita leerlo',
     "{} is missing in the {} folder: the port's engine needs to read it"),
    ('{}: ya convertido',
     '{}: already converted'),
    ('quitado el verde de la clave en {} graficos de Joey',
     'green key colour removed from {} Joey images'),
    ('falta {}: se vuelve a crear',
     '{} is missing: creating it again'),
    ('ERROR: no se pudo descargar la app ({})',
     'ERROR: the app could not be downloaded ({})'),
    ('Se creo la llave de tu APK en PoC Data/{}: si la borras, el proximo no se podra instalar encima.',
     'The key for your APK was created in PoC Data/{}: if you delete it, the next one cannot be installed over this one.'),
    ('Cancelado. Lo ya hecho se conserva; al volver a iniciar continua.',
     'Cancelled. Finished work is kept; it continues when you start again.'),
    ('Cancelado.',
     'Cancelled.'),
    ('No encuentro Data.dat en {}',
     'Data.dat was not found in {}'),
    ('{}: su interfaz es de una version anterior, se rehace',
     '{}: its interface is from an older version, rebuilding it'),
    ('{}: comprobando imagen por imagen; solo se rehacen las danadas (unos minutos)',
     '{}: checking image by image; only damaged ones are rebuilt (a few minutes)'),
    ('{}: no se eligio esta vez, conserva su interfaz anterior',
     '{}: not selected this time, keeping its previous interface'),
    ('{}: voces en {} agregadas ({} sonidos)',
     '{}: {} voices added ({} sounds)'),
    ('ERROR: no se pudieron sacar las voces de {} ({})',
     'ERROR: the voices could not be read from {} ({})'),
    ('ERROR: no se pudo crear el APK ({}). El paquete .pck quedo en la carpeta "{}"',
     'ERROR: the APK could not be created ({}). The .pck package is in the "{}" folder'),
    ('(no pude hacer la revision final: {})',
     '(the final check could not be done: {})'),
    ('ERROR al abrir el juego: {}',
     'ERROR opening the game: {}'),
    ('ERROR: {} no es un Voice.dat de Power of Chaos',
     'ERROR: {} is not a Power of Chaos Voice.dat'),
    ('ERROR: {} esta cortado: copialo de nuevo',
     'ERROR: {} is incomplete: copy it again'),
    ('ERROR: no hay espacio libre para las voces',
     'ERROR: there is no free space for the voices'),
    ('{} no esta instalado: sus voces no se agregan',
     '{} is not installed: its voices are not added'),
    ('{} ya tiene las voces en {}',
     '{} already has the {} voices'),
    ('los juegos no caben en un solo APK',
     'the games do not fit in a single APK'),
    ('listo: {} ({} MB)',
     'ready: {} ({} MB)'),
    ('falta {}',
     '{} is missing'),
]
PALABRAS_EN = {"español": "Spanish", "inglés": "English", "alemán": "German", "francés": "French", "italiano": "Italian", "japonés": "Japanese"}
_REGLAS_EN = []


def registro_en(texto):
    """Una linea del registro en ingles; lo que no conoce (salida de otras herramientas) queda como esta."""
    import re
    if not _REGLAS_EN:
        for es, en in REGISTRO_EN:
            _REGLAS_EN.append((re.compile("^(\\s*)" + re.escape(es).replace(r"\{\}", "(.*?)") + "$", re.S), en))
    def linea(l, hondo=0):
        for regla, en in _REGLAS_EN:
            m = regla.match(l)
            if m:
                datos = [PALABRAS_EN.get(d, d) for d in m.groups()[1:]]
                if hondo < 2:   # un aviso puede llevar otro dentro: "ERROR: ...", "AVISO: a; b"
                    datos = ["; ".join(linea(x, hondo + 1) for x in d.split("; ")) for d in datos]
                for d in datos:
                    en = en.replace("{}", d, 1)
                return m.group(1) + en
        m = re.match(r"^(\s*(?:ERROR|cartas_hd|cartas_base|cartas_clasicas|interfaz_hd): )(.+)$", l, re.S)
        return m.group(1) + linea(m.group(2), hondo + 1) if m and hondo < 3 else l
    return linea(texto)


IDIOMAS = {"Español": "es", "English": "en"}
# paleta (verde de Joey, acero suave y naranja del logo)
C = {"bg": "#07130e", "p": "#0e2219", "p2": "#153327", "g": "#2fbf7a", "o": "#f39a1f", "t": "#e9f2ec", "m": "#8fb0a0",
     "ok": "#4fd68b", "bad": "#ee6a52", "line": "#2b5a46", "campo": "#06100b", "hd1": "#eaf5ee", "hd2": "#d3e9dc",
     "verde_osc": "#0a4a2e", "rojo": "#b3261e"}


def reloj_txt(seg):
    """75 -> 1:15; 3675 -> 1:01:15"""
    seg = int(seg)
    h, m, s = seg // 3600, seg // 60 % 60, seg % 60
    return "%d:%02d:%02d" % (h, m, s) if h else "%d:%02d" % (m, s)


def idioma_instalado(salida):
    """Idioma de textos del juego instalado en esa carpeta, con el nombre que usa la ventana. "" si no hay."""
    try:
        with open(os.path.join(salida, "PoC Data", "content.cfg"), encoding="utf-8") as fh:
            letra = next(l.split("=", 1)[1].strip().strip('"') for l in fh if l.startswith("language="))
    except (OSError, StopIteration):
        return ""
    codigo = {"s": "spa", "e": "eng", "f": "fra", "g": "ger", "i": "ita", "j": "jpn"}.get(letra)
    return next((n for n, c in IDIOMAS_TEXTO.items() if c == codigo), "")


def ventana():
    import queue
    import tkinter as tk
    from tkinter import filedialog, ttk
    w = tk.Tk()
    sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
    w.geometry("%dx%d+%d+%d" % (min(860, sw - 40), min(800, sh - 80), max(0, (sw - 860) // 2), 10)); w.minsize(700, 560)
    w.configure(bg=C["bg"])
    try:
        _ic = os.path.join(AQUI, "icono.png")
        if os.path.exists(_ic):
            _icono = tk.PhotoImage(file=_ic); w.iconphoto(True, _icono); w._icono = _icono
    except Exception:
        pass
    estilo = ttk.Style(w)
    try:
        estilo.theme_use("clam")
    except Exception:
        pass
    estilo.configure("V.Horizontal.TProgressbar", troughcolor=C["campo"], background=C["g"], bordercolor=C["line"],
                     lightcolor=C["g"], darkcolor=C["g"])
    estilo.configure("V.TCombobox", fieldbackground=C["campo"], background=C["p2"], foreground=C["t"],
                     arrowcolor=C["o"], bordercolor=C["line"], lightcolor=C["line"], darkcolor=C["line"])
    estilo.map("V.TCombobox", fieldbackground=[("readonly", C["campo"])], foreground=[("readonly", C["t"])],
               selectbackground=[("readonly", C["campo"])], selectforeground=[("readonly", C["t"])])
    cfg = os.path.join(AQUI, "launcher_ventana.json")
    try:
        ult = json.load(open(cfg, encoding="utf-8"))
    except Exception:
        ult = {}
    lang = tk.StringVar(value=ult.get("idioma", "English"))   # la primera vez en ingles; despues, el que se eligio
    data = tk.StringVar(value=ult.get("data", ""))
    voz = tk.StringVar(value="")    # las voces salen de la carpeta de cada juego
    voz2 = tk.StringVar(value="")
    salida = tk.StringVar(value=ult.get("salida") or carpeta_por_defecto())
    # Si el juego ya esta instalado se respeta su idioma: ACTUALIZAR desde un launcher nuevo no debe cambiarlo.
    texto = tk.StringVar(value=ult.get("texto") or idioma_instalado(salida.get()) or "English")
    paleta = tk.StringVar(value=ult.get("paleta", "oscura"))
    exe_hallado = {"ruta": ult.get("exe", "") if re_valido(ult.get("exe", "x")) else ""}
    descargar = tk.BooleanVar(value=ult.get("descargar", True))
    rapido = tk.BooleanVar(value=ult.get("rapido", True))
    if data.get() and os.path.isfile(data.get()):   # version anterior: guardaba el Data.dat de Joey
        data.set(os.path.dirname(os.path.dirname(data.get())))
    if not data.get():   # lo habitual: el launcher esta junto a los juegos
        casa = os.path.normcase(os.path.expanduser("~"))
        for d in (os.path.dirname(AQUI), os.path.dirname(os.path.dirname(AQUI))):
            if os.path.normcase(d) == casa or len(d) <= 3:   # nunca recorrer toda la carpeta del usuario ni un disco
                continue
            if detectar_juegos(d):
                data.set(d); break
    marcas = {4: tk.BooleanVar(value=True), 5: tk.BooleanVar(value=True), 6: tk.BooleanVar(value=True),
              7: tk.BooleanVar(value=True)}
    cola = queue.Queue()
    estado = {"buscando": False, "actual": 0, "hechas": set(), "log": False, "solo": False, "rep": False}
    t = lambda k: TXT[IDIOMAS[lang.get()]][k]

    # ---------- cabecera suave con Joey
    cab = tk.Canvas(w, height=84, highlightthickness=0, bg=C["hd1"])
    cab.pack(fill="x")
    def degradado(_e=None):
        cab.delete("fondo")
        ancho = max(cab.winfo_width(), 10)
        for i in range(84):
            f = i / 83.0
            col = "#%02x%02x%02x" % tuple(int(int(C["hd1"][j:j + 2], 16) * (1 - f) + int(C["hd2"][j:j + 2], 16) * f) for j in (1, 3, 5))
            cab.create_line(0, i, ancho, i, fill=col, tags="fondo")
        cab.create_rectangle(0, 80, ancho, 84, fill=C["verde_osc"], outline="", tags="fondo")
        cab.tag_lower("fondo")
        if "sel" in globals_cab:
            cab.coords(globals_cab["sel"], ancho - 18, 24)
    globals_cab = {}
    x_txt = 20
    foto = os.path.join(AQUI, "joey.png")
    if os.path.exists(foto):
        try:
            img = tk.PhotoImage(file=foto)
            cab.create_image(16, 8, anchor="nw", image=img); cab.img = img
            x_txt = 16 + img.width() + 14
        except Exception:
            pass
    cab.create_text(x_txt, 18, anchor="w", text="YU-GI-OH! POWER OF CHAOS", fill=C["rojo"], font=("Segoe UI", 8, "bold"))
    cab.create_text(x_txt, 46, anchor="w", text="YUGI · KAIBA · JOEY", fill=C["verde_osc"], font=("Georgia", 22, "bold"), tags="tit")
    bb = cab.bbox("tit")
    cab.create_text(bb[2] + 8, 46, anchor="w", text="HD", fill=C["o"], font=("Georgia", 22, "bold"))
    lb_idioma = tk.Label(cab, bg=C["hd1"], fg="#3a5a4c", font=("Segoe UI", 9))
    sel = ttk.Combobox(cab, textvariable=lang, values=list(IDIOMAS), state="readonly", width=10)
    globals_cab["sel"] = cab.create_window(0, 24, anchor="ne", window=sel)
    globals_cab["lb"] = cab.create_window(0, 24, anchor="ne", window=lb_idioma)
    def pos_idioma(_e=None):
        degradado()
        ancho = cab.winfo_width()
        cab.coords(globals_cab["sel"], ancho - 16, 14)
        cab.coords(globals_cab["lb"], ancho - 16 - sel.winfo_reqwidth() - 8, 16)
    cab.bind("<Configure>", pos_idioma)

    # ---------- barra de accion fija abajo (siempre visible)
    pie = tk.Frame(w, bg=C["bg"], padx=22); pie.pack(side="bottom", fill="x", pady=(4, 12))
    zona = tk.Frame(w, bg=C["bg"]); zona.pack(fill="both", expand=True)
    lienzo = tk.Canvas(zona, bg=C["bg"], highlightthickness=0)
    barra_v = tk.Scrollbar(zona, orient="vertical", command=lienzo.yview)
    lienzo.configure(yscrollcommand=barra_v.set)
    barra_v.pack(side="right", fill="y"); lienzo.pack(side="left", fill="both", expand=True)
    cuerpo = tk.Frame(lienzo, bg=C["bg"], padx=22)
    cuerpo_id = lienzo.create_window((0, 0), window=cuerpo, anchor="nw")
    def ajustar_zona(_e=None):
        lienzo.configure(scrollregion=lienzo.bbox("all"))
        lienzo.itemconfigure(cuerpo_id, width=max(lienzo.winfo_width(), 100))
    cuerpo.bind("<Configure>", ajustar_zona); lienzo.bind("<Configure>", ajustar_zona)
    def rueda(e):
        lienzo.yview_scroll(-1 if getattr(e, "delta", 0) > 0 or getattr(e, "num", 0) == 4 else 1, "units")
    w.bind_all("<MouseWheel>", rueda); w.bind_all("<Button-4>", rueda); w.bind_all("<Button-5>", rueda)
    sub = tk.Label(cuerpo, bg=C["bg"], fg=C["m"], anchor="w", justify="left", wraplength=800); sub.pack(fill="x", pady=(10, 6))

    def panel(num_key, num):
        fila = tk.Frame(cuerpo, bg=C["bg"]); fila.pack(fill="x", pady=5)
        tk.Frame(fila, bg=C["g"], width=4).pack(side="left", fill="y")
        cont = tk.Frame(fila, bg=C["p"], padx=14, pady=10); cont.pack(side="left", fill="x", expand=True)
        cab_p = tk.Frame(cont, bg=C["p"]); cab_p.pack(fill="x", pady=(0, 6))
        n = tk.Canvas(cab_p, width=22, height=22, bg=C["p"], highlightthickness=0); n.pack(side="left")
        n.create_oval(1, 1, 21, 21, fill=C["o"], outline=""); n.create_text(11, 11, text=str(num), fill="#2b1202", font=("Segoe UI", 9, "bold"))
        tit = tk.Label(cab_p, bg=C["p"], fg=C["g"], font=("Segoe UI", 9, "bold")); tit.pack(side="left", padx=8)
        inner = tk.Frame(cont, bg=C["p"]); inner.pack(fill="x")   # aqui dentro cada panel usa pack O grid, nunca ambos
        return inner, tit
    def boton(parent, texto="", cmd=None, **kw):
        return tk.Button(parent, text=texto, command=cmd, bg=C["p"], fg=C["o"], activebackground=C["p2"], activeforeground=C["o"],
                         relief="flat", highlightthickness=1, highlightbackground=C["o"], bd=0, padx=10, pady=3,
                         font=("Segoe UI", 9), cursor="hand2", **kw)
    def entrada(parent, var):
        return tk.Entry(parent, textvariable=var, bg=C["campo"], fg=C["t"], insertbackground=C["t"], relief="flat",
                        highlightthickness=1, highlightbackground=C["line"], highlightcolor=C["g"], font=("Segoe UI", 9))

    # 1 herramientas: dos fichas
    p1, t1 = panel("p1", 1)
    fichas = tk.Frame(p1, bg=C["p"]); fichas.pack(fill="x")
    fichas.columnconfigure(0, weight=1, uniform="f"); fichas.columnconfigure(1, weight=1, uniform="f")
    def ficha(col):
        f = tk.Frame(fichas, bg=C["p2"], padx=10, pady=8); f.grid(row=0, column=col, sticky="we", padx=(0 if col == 0 else 6, 0))
        nombre = tk.Label(f, bg=C["p2"], fg=C["t"], anchor="w", font=("Segoe UI", 9, "bold")); nombre.pack(fill="x")
        fila = tk.Frame(f, bg=C["p2"]); fila.pack(fill="x", pady=(2, 0))
        b = boton(fila, "")
        st = tk.Label(fila, bg=C["p2"], fg=C["m"], anchor="w", justify="left", wraplength=300, font=("Segoe UI", 9)); st.pack(side="left", fill="x", expand=True)
        return nombre, b, st
    n_re, b_re, st_re = ficha(0)
    n_py, b_py, st_py = ficha(1)

    # 2 archivos
    p2, t2 = panel("p2", 2)
    p2.columnconfigure(1, weight=1)
    def examinar(v, arch):
        d = filedialog.askopenfilename() if arch else filedialog.askdirectory()
        if d:
            v.set(d)
    lb_data = tk.Label(p2, bg=C["p"], fg=C["m"], anchor="w"); lb_data.grid(row=0, column=0, sticky="w", pady=4, padx=(0, 10))
    entrada(p2, data).grid(row=0, column=1, sticky="we", ipady=3)
    bx_data = boton(p2, "", lambda: examinar(data, False)); bx_data.grid(row=0, column=2, padx=(8, 0))
    info_juegos = tk.Label(p2, bg=C["p"], fg=C["m"], anchor="w", font=("Segoe UI", 8)); info_juegos.grid(row=6, column=1, sticky="w")
    lb_voz = tk.Label(p2, bg=C["p"], fg=C["m"], anchor="w"); lb_voz.grid(row=1, column=0, sticky="w", pady=4, padx=(0, 10))
    entrada(p2, voz).grid(row=1, column=1, sticky="we", ipady=3)
    bx_voz = boton(p2, "", lambda: examinar(voz, True)); bx_voz.grid(row=1, column=2, padx=(8, 0))
    info_voz = tk.Label(p2, bg=C["p"], fg=C["m"], anchor="w", font=("Segoe UI", 8)); info_voz.grid(row=2, column=1, sticky="w")
    lb_voz2 = tk.Label(p2, bg=C["p"], fg=C["m"], anchor="w"); lb_voz2.grid(row=3, column=0, sticky="w", pady=4, padx=(0, 10))
    entrada(p2, voz2).grid(row=3, column=1, sticky="we", ipady=3)
    bx_voz2 = boton(p2, "", lambda: examinar(voz2, True)); bx_voz2.grid(row=3, column=2, padx=(8, 0))
    info_voz2 = tk.Label(p2, bg=C["p"], fg=C["m"], anchor="w", font=("Segoe UI", 8)); info_voz2.grid(row=4, column=1, sticky="w")
    for wd in (lb_voz, bx_voz, info_voz, lb_voz2, bx_voz2, info_voz2):
        wd.grid_remove()
    for wd in p2.grid_slaves():
        if isinstance(wd, tk.Entry) and int(wd.grid_info().get("row", 0)) in (1, 3):
            wd.grid_remove()
    lb_txt = tk.Label(p2, bg=C["p"], fg=C["m"], anchor="w"); lb_txt.grid(row=5, column=0, sticky="w", pady=4, padx=(0, 10))
    ttk.Combobox(p2, textvariable=texto, values=list(IDIOMAS_TEXTO), state="readonly", width=18, style="V.TCombobox").grid(row=5, column=1, sticky="w")

    # 3 que crear: tarjetas activables
    p3, t3 = panel("p3", 3)
    rej = tk.Frame(p3, bg=C["p"]); rej.pack(fill="x")
    rej.columnconfigure(0, weight=1, uniform="c"); rej.columnconfigure(1, weight=1, uniform="c")
    tarjetas = {}
    def tarjeta(n, k, fila, col):
        borde = tk.Frame(rej, bg=C["g"], padx=2, pady=2); borde.grid(row=fila, column=col, sticky="we", padx=(0, 8) if col == 0 else 0, pady=4)
        cj = tk.Frame(borde, bg=C["p2"], padx=10, pady=7, cursor="hand2"); cj.pack(fill="x")
        tick = tk.Label(cj, bg=C["p2"], fg=C["o"], font=("Segoe UI", 11, "bold")); tick.pack(side="right")
        tt = tk.Label(cj, bg=C["p2"], fg=C["t"], anchor="w", font=("Segoe UI", 9, "bold")); tt.pack(fill="x")
        ss = tk.Label(cj, bg=C["p2"], fg=C["m"], anchor="w", font=("Segoe UI", 8)); ss.pack(fill="x")
        def refrescar(*_):
            on = marcas[n].get()
            borde.config(bg=C["g"] if on else C["line"]); tick.config(text="✓" if on else "")
            tt.config(fg=C["t"] if on else C["m"])
        def alternar(_e=None):
            marcas[n].set(not marcas[n].get()); refrescar()
        for wd in (cj, tick, tt, ss):
            wd.bind("<Button-1>", alternar)
        refrescar()
        tarjetas[n] = (tt, ss, k)
    for n, k, f_, c_ in ((4, "c_cartas", 0, 0), (5, "c_clas", 0, 1), (6, "c_ui", 1, 0), (7, "c_glos", 1, 1)):
        tarjeta(n, k, f_, c_)
    fp = tk.Frame(p3, bg=C["p"]); fp.pack(fill="x", pady=(6, 0))
    lb_pal = tk.Label(fp, bg=C["p"], fg=C["m"]); lb_pal.pack(side="left")
    cb_pal = ttk.Combobox(fp, state="readonly", width=10, style="V.TCombobox"); cb_pal.pack(side="left", padx=8)
    def pal_cambia(_e=None):
        paleta.set("clara" if cb_pal.current() == 1 else "oscura")
    cb_pal.bind("<<ComboboxSelected>>", pal_cambia)

    # 4 instalar en + opciones
    p4, t4 = panel("p4", 4)
    p4.columnconfigure(0, weight=1)
    entrada(p4, salida).grid(row=0, column=0, sticky="we", ipady=3)
    bx_sal = boton(p4, "", lambda: examinar(salida, False)); bx_sal.grid(row=0, column=1, padx=(8, 0))
    c_desc = tk.Checkbutton(p4, variable=descargar, bg=C["p"], fg=C["t"], selectcolor=C["campo"], activebackground=C["p"],
                            activeforeground=C["t"], anchor="w", justify="left", wraplength=700, font=("Segoe UI", 9))
    c_desc.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
    prev = tk.Label(p4, bg=C["p"], fg=C["m"], anchor="w", justify="left", wraplength=720, font=("Segoe UI", 8)); prev.grid(row=2, column=0, columnspan=2, sticky="w")
    c_rap = tk.Checkbutton(p4, variable=rapido, bg=C["p"], fg=C["t"], selectcolor=C["campo"], activebackground=C["p"],
                           activeforeground=C["t"], anchor="w", justify="left", wraplength=700, font=("Segoe UI", 9))
    c_rap.grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))

    # ---------- pie: accion, progreso, etapas, registro
    nota = tk.Label(pie, bg=C["bg"], fg=C["m"], anchor="w", justify="left", wraplength=800, font=("Segoe UI", 8)); nota.pack(fill="x", pady=(0, 6))
    fa = tk.Frame(pie, bg=C["bg"]); fa.pack(fill="x")
    b_inicio = tk.Button(fa, bg=C["o"], fg="#2b1202", activebackground="#ffb73d", activeforeground="#2b1202", relief="flat",
                         font=("Georgia", 13, "bold"), cursor="hand2", pady=8, bd=0)
    b_inicio.pack(side="left", fill="x", expand=True)
    b_jugar = tk.Button(fa, bg=C["g"], fg="#04180f", activebackground="#4fd68b", activeforeground="#04180f", relief="flat",
                        font=("Georgia", 13, "bold"), cursor="hand2", pady=8, padx=22, bd=0)
    fa2 = tk.Frame(pie, bg=C["bg"]); fa2.pack(fill="x")   # segunda fila: asi nada se corta con las letras de Windows
    b_borrar = tk.Button(fa2, bg=C["p2"], fg=C["t"], activebackground=C["line"], activeforeground=C["t"], relief="flat",
                         highlightthickness=1, highlightbackground=C["line"], padx=14, pady=8, bd=0, cursor="hand2", font=("Segoe UI", 9))
    b_voces = tk.Button(fa2, bg=C["p2"], fg=C["t"], activebackground=C["line"], activeforeground=C["t"], relief="flat",
                        highlightthickness=1, highlightbackground=C["line"], padx=14, pady=8, bd=0, cursor="hand2", font=("Segoe UI", 9))
    # Al instalar, las voces salen de la carpeta de cada juego; este boton suma otros idiomas despues.
    b_rep = tk.Button(fa, bg=C["p2"], fg=C["t"], activebackground=C["line"], activeforeground=C["t"], relief="flat",
                      highlightthickness=1, highlightbackground=C["line"], padx=14, pady=8, bd=0, cursor="hand2", font=("Segoe UI", 9))
    b_rep.pack(side="left", padx=(10, 0))
    b_and = tk.Button(fa2, bg=C["p2"], fg=C["t"], activebackground=C["line"], activeforeground=C["t"], relief="flat",
                      highlightthickness=1, highlightbackground=C["line"], padx=14, pady=8, bd=0, cursor="hand2", font=("Segoe UI", 9))
    b_and.pack(side="left", padx=(0, 10), pady=(8, 0))   # siempre: sin el juego instalado, primero lo instala
    b_cancel = tk.Button(fa, state="disabled", bg=C["p"], fg=C["m"], relief="flat", highlightthickness=1,
                         highlightbackground=C["line"], padx=18, pady=8, bd=0, font=("Segoe UI", 10))
    b_cancel.pack(side="left", padx=(10, 0))
    barra = ttk.Progressbar(pie, maximum=1000, style="V.Horizontal.TProgressbar"); barra.pack(fill="x", pady=(10, 4))
    lista = tk.Frame(pie, bg=C["bg"]); lista.pack(fill="x")
    chips = {}
    fila_t = tk.Frame(pie, bg=C["bg"]); fila_t.pack(fill="x")
    reloj = tk.Label(fila_t, bg=C["bg"], fg=C["o"], anchor="e", font=("Segoe UI", 10, "bold")); reloj.pack(side="right")
    etq = tk.Label(fila_t, bg=C["bg"], fg=C["m"], anchor="w", font=("Segoe UI", 9)); etq.pack(side="left", fill="x", expand=True)
    b_log = tk.Label(pie, bg=C["bg"], fg=C["o"], anchor="w", cursor="hand2", font=("Segoe UI", 9)); b_log.pack(fill="x")
    caja = tk.Text(pie, height=6, state="disabled", font=("Consolas", 9), bg=C["campo"], fg=C["t"], relief="flat", highlightthickness=1,
                   highlightbackground=C["line"])

    def etapas_elegidas():
        if estado.get("android") or estado.get("voces"):
            return []
        if estado["solo"]:
            return [1, 8, 9]
        if estado["rep"]:
            return [1, 4, 5, 6, 7, 8, 9]
        return [1, 2, 3] + [n for n, v in marcas.items() if v.get()] + [8, 9]
    def pintar_etapas():
        for wd in lista.winfo_children():
            wd.destroy()
        for n in sorted(etapas_elegidas()):
            if n == 1:
                continue
            marca = "✓" if n in estado["hechas"] else ("✗" if n == estado.get("fallo") else ("●" if n == estado["actual"] else "○"))
            col = C["ok"] if n in estado["hechas"] else (C["bad"] if n == estado.get("fallo") else (C["o"] if n == estado["actual"] else C["m"]))
            tk.Label(lista, text="%s %s" % (marca, t("et")[n]), bg=C["bg"], fg=col, font=("Segoe UI", 9)).pack(side="left", padx=(0, 14))
    def alternar_log(_e=None):
        estado["log"] = not estado["log"]
        if estado["log"]:
            caja.pack(fill="x", pady=(4, 0))
        else:
            caja.pack_forget()
        b_log.config(text=t("ocultar_log") if estado["log"] else t("ver_log"))
    b_log.bind("<Button-1>", alternar_log)

    def carpeta_salida():
        return salida.get() or carpeta_por_defecto()
    def juego_listo():
        return bool(exes_instalados(carpeta_salida())) and os.path.exists(os.path.join(carpeta_salida(), "poc_config.json"))
    def actualizar_jugar():
        hay = juego_listo()
        if hay and not b_jugar.winfo_ismapped():
            b_jugar.pack(side="left", padx=(10, 0), before=b_cancel)
        elif not hay and b_jugar.winfo_ismapped():
            b_jugar.pack_forget()
        if hay and not b_voces.winfo_ismapped():
            b_voces.pack(side="left", padx=(0, 10), pady=(8, 0), after=b_and)
        elif not hay and b_voces.winfo_ismapped():
            b_voces.pack_forget()
        mb = _mb_herr()
        if hay and mb > 0 and str(b_cancel.cget("state")) != "normal":
            b_borrar.config(text=t("b_borrar") % mb)
            if not b_borrar.winfo_ismapped():
                b_borrar.pack(side="right", pady=(8, 0))
        elif b_borrar.winfo_ismapped():
            b_borrar.pack_forget()
    def _carpeta_herr():
        return os.path.join(carpeta_salida(), "herramientas")
    def _mb_herr():
        tot = 0
        for raiz, _, fs in os.walk(_carpeta_herr()):
            for f in fs:
                try:
                    tot += os.path.getsize(os.path.join(raiz, f))
                except OSError:
                    pass
        return tot >> 20
    def borrar_herramientas():
        from tkinter import messagebox
        mb = _mb_herr()
        if mb <= 0 or not messagebox.askyesno("Launcher", t("borrar_q") % mb):
            return
        shutil.rmtree(_carpeta_herr(), ignore_errors=True)   # solo <salida>/herramientas; nunca el juego, los datos ni un Real-ESRGAN propio del usuario
        if str(exe_hallado["ruta"] or "").startswith(_carpeta_herr()):
            exe_hallado["ruta"] = ""
        log(t("borrado") % mb)
        estado_herr(); actualizar_jugar()
    def jugar():
        hay = exes_instalados(carpeta_salida())
        exe_j = os.path.join(carpeta_salida(), GAME_EXE if GAME_EXE in hay else (hay[0] if hay else GAME_EXE))
        try:
            subprocess.Popen([exe_j], cwd=carpeta_salida())
        except Exception as e:
            log("ERROR al abrir el juego: %s" % e)
    def mostrar(b, st, falta):
        if falta and not b.winfo_ismapped():
            b.pack(side="left", before=st, padx=(0, 8))
        elif not falta and b.winfo_ismapped():
            b.pack_forget()
    def punto(st, ok, texto):
        st.config(text=("● " if ok is not None else "") + texto, fg={True: C["ok"], False: C["bad"], None: C["o"]}[ok])
    def estado_herr():
        exe = "realesrgan-ncnn-vulkan" + (".exe" if sys.platform == "win32" else "")
        local = os.path.join(carpeta_salida(), "herramientas", "realesrgan", exe)
        re_ok = os.path.exists(local) or bool(exe_hallado["ruta"])
        # Real-CUGAN es el escalador principal (se baja solo al instalar); Real-ESRGAN queda de respaldo.
        cu_nm = "realcugan-ncnn-vulkan" + (".exe" if sys.platform == "win32" else "")
        cu_dir = os.path.join(carpeta_salida(), "herramientas", "realcugan")
        cu_ok = os.path.isdir(cu_dir) and any(cu_nm in fs for _, _, fs in os.walk(cu_dir))
        if cu_ok:
            punto(st_re, True, t("ok"))   # sin ruta: no se muestra donde esta en el PC
        elif descargar.get():
            punto(st_re, None, t("cugan_baja"))
        elif re_ok:
            punto(st_re, True, "Real-ESRGAN: " + t("ok"))
        elif not estado["buscando"]:
            punto(st_re, False, t("falta"))
        mostrar(b_re, st_re, not (cu_ok or re_ok or descargar.get()) and not estado["buscando"])
        punto(st_py, None, t("buscando")); mostrar(b_py, st_py, False)
        def hilo():
            ok = FROZEN or all(subprocess.run([sys.executable, "-c", "import " + m], capture_output=True, creationflags=(0x08000000 if sys.platform=="win32" else 0)).returncode == 0
                     for m in ("PIL", "numpy", "cv2"))
            cola.put(("py", ok))
        threading.Thread(target=hilo, daemon=True).start()
    def textos(*_):
        l = IDIOMAS[lang.get()]
        w.title("Yu-Gi-Oh! Power of Chaos HD")
        lb_idioma.config(text=t("idioma")); sub.config(text=t("sub"))
        for tw, k in ((t1, "p1"), (t2, "p2"), (t3, "p3"), (t4, "p4")):
            tw.config(text=t(k).upper())
        n_re.config(text=t("re")); n_py.config(text=t("py")); b_re.config(text=t("b_inst")); b_py.config(text=t("b_inst"))
        lb_data.config(text=t("data")); lb_voz.config(text=t("voice") + " " + t("voice_nota")); lb_txt.config(text=t("texto"))
        bx_data.config(text=t("ex")); bx_voz.config(text=t("ex")); bx_sal.config(text=t("cambiar"))
        for n, (tt, ss, k) in tarjetas.items():
            tt.config(text=t(k)); ss.config(text=t(k + "_s"))
        lb_pal.config(text=t("paleta")); cb_pal.config(values=[t("oscura"), t("clara")]); cb_pal.current(1 if paleta.get() == "clara" else 0)
        c_desc.config(text=t("desc")); c_rap.config(text=t("rapido")); nota.config(text=t("nota"))
        b_inicio.config(text=t("inicio")); b_voces.config(text=t("b_voces")); b_rep.config(text=t("b_rep")); b_and.config(text=t("b_and")); lb_voz2.config(text=t("voice2")); bx_voz2.config(text=t("ex")); b_cancel.config(text=t("cancelar")); b_jugar.config(text=t("jugar"))
        b_log.config(text=t("ocultar_log") if estado["log"] else t("ver_log"))
        pintar_etapas(); revisar()
    def revisar(*_):
        j = detectar_juegos(data.get())
        info_juegos.config(text=("● " + t("encontrados") + ", ".join(NOMBRE_EXE[x] for x in j)) if j else ("● " + t("sin_juegos") if data.get() else ""),
                           fg=C["ok"] if j else C["bad"])
        s = carpeta_salida()
        instalado = os.path.exists(os.path.join(s, "importado.json"))
        prev.config(text=t("prev") if instalado else "")
        b_inicio.config(text=t("actualizar") if instalado else t("inicio"))
        actualizar_jugar()
        v = voz.get()
        if not v:
            info_voz.config(text="")
        else:
            lg = idioma_voz(v)
            info_voz.config(text=("● " + t("voz_ok") + {"es": "Español", "en": "English"}[lg]) if lg else "● " + t("voz_mala"),
                            fg=C["ok"] if lg else C["bad"])
        v2 = voz2.get()
        if not v2:
            info_voz2.config(text="")
        else:
            lg2 = idioma_voz(v2)
            info_voz2.config(text=("● " + t("voz_ok") + {"es": "Español", "en": "English"}[lg2]) if lg2 else "● " + t("voz_mala"),
                             fg=C["ok"] if lg2 else C["bad"])
    def log(s):
        cola.put(("log", oculta(s)))
    def prog(f, txt=""):
        cola.put(("prog", f, oculta(txt)))
    tr = lambda x: registro_en(x) if IDIOMAS[lang.get()] == "en" else x
    def marcar_tiempo():
        """Tiempo total desde que se pulso el boton; se queda quieto al terminar."""
        if estado.get("t0"):
            reloj.config(text="%s  %s" % (t("tiempo"), reloj_txt((estado.get("t1") or time.monotonic()) - estado["t0"])))
    def bombeo():
        marcar_tiempo()
        try:
            while True:
                m = cola.get_nowait()
                if m[0] == "log":
                    caja.config(state="normal"); caja.insert("end", tr(m[1]) + "\n"); caja.see("end"); caja.config(state="disabled")
                elif m[0] == "prog":
                    barra["value"] = int(m[1] * 1000); etq.config(text="%d %%" % int(m[1] * 100))
                    ids = {v: k for k, v in ETAPAS.items()}
                    if m[2].startswith("aviso:"):
                        try:
                            from tkinter import messagebox
                            messagebox.showwarning("Launcher", t("aviso") + "\n\n" + tr(m[2][6:]))
                        except Exception:
                            pass
                        continue
                    if m[2].startswith("ok:") or m[2].startswith("err:"):
                        malo = m[2].startswith("err:")
                        nm, _, det = m[2].split(":", 1)[1].partition("|")
                        n_ = ids.get(nm)
                        if n_ and not malo:
                            estado["hechas"].add(n_); pintar_etapas()
                            ahora = time.monotonic()
                            linea = "✓ %s — %s  (%s)" % (t("et")[n_], t("et_ok"), reloj_txt(ahora - estado.get("t_et", ahora)))
                            caja.config(state="normal"); caja.insert("end", linea + "\n"); caja.see("end"); caja.config(state="disabled")
                            etq.config(text="%d %%   ·   %s" % (int(m[1] * 100), linea))
                        elif n_:
                            estado["fallo"] = n_; estado["actual"] = 0; pintar_etapas()
                            linea = "✗ %s — %s: %s" % (t("et")[n_], t("et_mal"), tr(det))
                            caja.config(state="normal"); caja.insert("end", linea + "\n"); caja.see("end"); caja.config(state="disabled")
                            try:
                                from tkinter import messagebox
                                messagebox.showerror("Launcher", oculta(linea))
                            except Exception:
                                pass
                        continue
                    nom = ids.get(m[2])
                    if nom and nom != estado["actual"]:
                        if estado["actual"]:
                            estado["hechas"].add(estado["actual"])
                        estado["actual"] = nom; estado["t_et"] = time.monotonic(); pintar_etapas()
                elif m[0] == "fin":
                    estado["t1"] = m[2]; marcar_tiempo()
                    caja.config(state="normal"); caja.insert("end", "%s %s\n" % (t("tiempo"), reloj_txt(estado["t1"] - estado.get("t0", estado["t1"])))); caja.see("end"); caja.config(state="disabled")
                    ocupado(False)
                    if m[1]:
                        estado["hechas"] |= set(etapas_elegidas()); estado["actual"] = 0; pintar_etapas()
                    etq.config(text=t("listo") if m[1] else t("error")); estado_herr(); actualizar_jugar()
                    if estado.get("android"):
                        if m[1]:
                            etq.config(text=t("and_ok"))
                            abrir_carpeta(os.path.join(carpeta_salida(), CARPETA_ANDROID))
                        elif not CANCELAR.is_set() and not estado["log"]:
                            alternar_log()   # el motivo esta en el registro
                    if estado.get("voces"):
                        if m[1]:
                            etq.config(text=t("vz_ok"))
                        if not CANCELAR.is_set() and not estado["log"]:
                            alternar_log()   # dice que idiomas quedaron en cada juego
                    despues, estado["despues"] = estado.get("despues"), None
                    if despues is not None and m[1] and juego_listo():
                        lanzar("android", lambda s, c=despues: crear_android(s, log, prog, c))
                elif m[0] == "herr":
                    estado_herr()
                elif m[0] == "py":
                    ok = m[1]
                    punto(st_py, ok, t("ok") if ok else t("falta")); mostrar(b_py, st_py, not ok)
                elif m[0] == "hallado":
                    estado["buscando"] = False
                    exe_hallado["ruta"] = m[1]
                    estado_herr()
        except queue.Empty:
            pass
        w.after(150, bombeo)
    def instalar(que):
        os.makedirs(carpeta_salida(), exist_ok=True)
        punto(st_re if que == "re" else st_py, None, t("instalando"))
        (b_re if que == "re" else b_py).pack_forget()
        def hilo():
            try:
                if que == "py":
                    asegurar_paquetes(log)
                else:
                    asegurar_realesrgan({"salida": carpeta_salida(), "log": log, "datos": {}})
            except Exception as e:
                log("ERROR: %s" % e)
            cola.put(("herr",))
        threading.Thread(target=hilo, daemon=True).start()
    def buscar_local():
        estado["buscando"] = True
        punto(st_re, None, t("buscando")); mostrar(b_re, st_re, False)
        def hilo():
            cola.put(("hallado", buscar_realesrgan(extra=[carpeta_salida()])))
        threading.Thread(target=hilo, daemon=True).start()
    def trabajo(args, kw):
        try:
            ok = ejecutar(*args, **kw)
        except Exception as e:
            log("ERROR: %s" % e); ok = False
        cola.put(("fin", ok, time.monotonic()))
    def iniciar(solo=False, rep=False):
        """Empieza la instalacion. True si arranco."""
        from tkinter import messagebox
        if not detectar_juegos(data.get()):
            etq.config(text=t("falta_data")); return
        vs = [x for x in (voz.get(), voz2.get()) if x]
        if any(not idioma_voz(x) for x in vs):
            etq.config(text=t("voz_mala")); return
        if len(vs) == 2 and idioma_voz(vs[0]) == idioma_voz(vs[1]):
            etq.config(text=t("voz_igual")); return
        if solo and not vs:
            etq.config(text=t("falta_voz")); return
        estado["solo"] = bool(solo); estado["rep"] = bool(rep); estado["android"] = estado["voces"] = False; estado["despues"] = None
        s = carpeta_salida(); salida.set(s)
        try:   # ~9 GB con los 3 juegos y todo marcado (medido en una instalacion real: 8,7 GB)
            d = s
            while d and not os.path.isdir(d) and os.path.dirname(d) != d:
                d = os.path.dirname(d)
            libre = shutil.disk_usage(d).free / 1024 ** 3
            if libre < 9 and any(m.get() for m in marcas.values()):
                if not messagebox.askyesno("Launcher", t("poco_espacio") % libre):
                    return
        except OSError:
            pass
        if en_onedrive(s):
            if not messagebox.askyesno("Launcher", t("onedrive_q")):
                return
        if rep and not os.path.isfile(os.path.join(s, "importado.json")):
            etq.config(text=t("rep_nada")); estado["rep"] = False; return
        os.makedirs(s, exist_ok=True)
        etapas = [1] if (solo or rep) else [1, 2, 3] + [n for n, v in marcas.items() if v.get()]
        try:
            json.dump({"idioma": lang.get(), "data": data.get(), "voz": voz.get(), "voz2": voz2.get(), "texto": texto.get(), "salida": s,
                       "descargar": descargar.get(), "paleta": paleta.get(), "exe": exe_hallado["ruta"], "rapido": rapido.get()},
                      open(cfg, "w", encoding="utf-8"))
        except Exception:
            pass
        estado["hechas"] = set(); estado["actual"] = 0; estado["fallo"] = None; pintar_etapas()
        estado["t0"] = estado["t_et"] = time.monotonic(); estado["t1"] = None
        ocupado(True)
        kw = dict(log=log, realesrgan=exe_hallado["ruta"], descargar=descargar.get(), rapido=rapido.get(), claro=(paleta.get() == "clara"),
                  progreso=prog, voice=vs, idioma_texto=IDIOMAS_TEXTO[texto.get()], reparar=bool(rep))
        threading.Thread(target=trabajo, args=((data.get(), s, etapas), kw), daemon=True).start()
        return True
    def ocupado(si):
        """Mientras trabaja solo queda Cancelar: abrir el juego o borrar herramientas a medias lo estropearia."""
        for b in (b_inicio, b_voces, b_rep, b_and, b_jugar, b_borrar):
            b.config(state="disabled" if si else "normal")
        b_cancel.config(state="normal" if si else "disabled")
    def abrir_carpeta(ruta):
        try:
            if sys.platform == "win32":
                os.startfile(ruta)
            else:
                subprocess.Popen(["xdg-open", ruta])
        except Exception:
            pass
    def iniciar_android():
        from tkinter import messagebox
        listo = juego_listo()
        if not listo and not detectar_juegos(data.get()):
            etq.config(text=t("falta_data")); return
        completo = messagebox.askyesnocancel("Launcher", t("and_q" if listo else "and_q2"))
        if completo is None:
            return
        if not listo:   # sin instalar: se instala y, al terminar bien, sigue solo con el telefono
            if iniciar():
                estado["despues"] = completo
            return
        lanzar("android", lambda s: crear_android(s, log, prog, completo))
    def iniciar_voces():
        rutas = filedialog.askopenfilenames(title=t("vz_pick"), filetypes=[("Voice.dat", "*.dat")])
        if rutas:
            lanzar("voces", lambda s: agregar_voces(s, list(rutas), log, prog))
    def lanzar(que, tarea):
        """Trabajo aparte de la instalacion (telefono, voces): mismos botones, barra, reloj y Cancelar."""
        estado["android"] = que == "android"; estado["voces"] = que == "voces"
        estado["hechas"] = set(); estado["actual"] = 0; estado["fallo"] = None; pintar_etapas()
        estado["t0"] = estado["t_et"] = time.monotonic(); estado["t1"] = None
        barra["value"] = 0; etq.config(text="0 %")
        ocupado(True)
        s = carpeta_salida()
        def hilo():
            try:
                ok = tarea(s)
            except Exception as e:
                log("ERROR: %s" % e); ok = False
            cola.put(("fin", ok, time.monotonic()))
        threading.Thread(target=hilo, daemon=True).start()
    def cancelar():
        CANCELAR.set(); b_cancel.config(state="disabled"); etq.config(text=t("cancelando"))
    b_inicio.config(command=iniciar); b_voces.config(command=iniciar_voces); b_rep.config(command=lambda: iniciar(False, True)); b_cancel.config(command=cancelar); b_jugar.config(command=jugar); b_borrar.config(command=borrar_herramientas); b_and.config(command=iniciar_android)
    b_re.config(command=lambda: instalar("re")); b_py.config(command=lambda: instalar("py"))
    lang.trace_add("write", textos)
    salida.trace_add("write", lambda *_: texto.set(idioma_instalado(carpeta_salida()) or texto.get()))
    for v in (salida, voz, voz2, data):
        v.trace_add("write", revisar)
    for v in marcas.values():
        v.trace_add("write", lambda *_: pintar_etapas())
    _ya = bool(exe_hallado["ruta"]) or os.path.isdir(os.path.join(carpeta_salida(), "herramientas", "realesrgan"))
    estado["buscando"] = not _ya   # al abrir: detecta Real-ESRGAN solo (como Python)
    textos(); estado_herr(); bombeo()
    if not _ya:
        w.after(300, buscar_local)
    w.mainloop()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--juego")
    ap.add_argument("--salida")
    ap.add_argument("--etapas", default="1,2,3")
    ap.add_argument("--fuentes", default="")
    ap.add_argument("--realesrgan", default="", help="ruta a realesrgan-ncnn-vulkan(.exe); sin ella, escalado normal")
    ap.add_argument("--no-descargar", action="store_true", help="no bajar Real-ESRGAN ni instalar paquetes por tu cuenta")
    ap.add_argument("--referencia", default="", help="carpeta cartas_hd de referencia para el glosario (marca las distintas)")
    ap.add_argument("--voice", default="", help="Voice.dat (version espanola o inglesa)")
    ap.add_argument("--idioma-texto", default="spa", help="spa, eng, fra, ger, ita o jpn")
    ap.add_argument("--claro", action="store_true", help="cartas clasicas con la paleta clara")
    ap.add_argument("--limite", type=int, default=0, help="solo las primeras N cartas (para probar)")
    a = ap.parse_args()
    if not a.juego:
        try:
            ventana()
        except Exception:
            import traceback
            txt = traceback.format_exc()
            try:
                open(os.path.join(AQUI, "launcher_error.txt"), "w", encoding="utf-8").write(oculta(txt))
            except Exception:
                pass
            try:
                import tkinter as _tk
                from tkinter import messagebox
                _r = _tk.Tk(); _r.withdraw()
                messagebox.showerror("Launcher", "No pude abrir la ventana. El detalle quedo en launcher_error.txt\n\n" + txt[-600:])
            except Exception:
                pass
            sys.exit(1)
    else:
        ok = ejecutar(a.juego, a.salida or os.path.join(a.juego, "poc_datos"),
                      [int(x) for x in a.etapas.split(",") if x], a.fuentes,
                      realesrgan=a.realesrgan, limite=a.limite, descargar=not a.no_descargar, claro=a.claro, referencia=a.referencia,
                      voice=a.voice, idioma_texto=a.idioma_texto)
        sys.exit(0 if ok else 1)
