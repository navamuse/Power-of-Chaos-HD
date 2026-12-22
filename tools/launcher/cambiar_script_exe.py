# -*- coding: utf-8 -*-
"""Pone el launcher.py actual dentro de un launcher ya compilado con PyInstaller (Windows o Linux), sin compilar en ese sistema.
Uso: python3.12 cambiar_script_exe.py <launcher compilado> <launcher.py> <salida>
Hace falta la MISMA version de Python con la que se compilo. Si launcher.py importa un modulo nuevo, no sirve: hay que compilar."""
import ast, marshal, os, struct, sys, zlib

MAGIA = b"MEI\014\013\012\013\016"
COOKIE = "!8sIIII64s"
FILA = "!IIIIBc"


def main(exe, script, salida):
    raw = open(exe, "rb").read()
    fin = raw.rindex(MAGIA)
    tam = struct.calcsize(COOKIE)
    _, largo, toc_pos, toc_largo, pyver, lib = struct.unpack(COOKIE, raw[fin:fin + tam])
    if pyver != sys.version_info[0] * 100 + sys.version_info[1]:
        sys.exit("El launcher es de Python %d; usa esa version" % pyver)
    ini = fin + tam - largo
    toc, p, filas = raw[ini + toc_pos:ini + toc_pos + toc_largo], 0, []
    n = struct.calcsize(FILA)
    while p < len(toc):
        l, pos, comp, sin, flag, tipo = struct.unpack(FILA, toc[p:p + n])
        filas.append([toc[p + n:p + l].rstrip(b"\0"), raw[ini + pos:ini + pos + comp], sin, flag, tipo])
        p += l
    pyz = next(f for f in filas if f[4] == b"z")[1]
    pos_toc = struct.unpack("!I", pyz[8:12])[0]
    dentro = {x[0] for x in marshal.loads(pyz[pos_toc:])}
    fuente = open(script, encoding="utf-8").read()
    base = os.path.join(os.path.dirname(os.path.abspath(exe)), "_internal", "base_library.zip")
    import zipfile
    if os.path.exists(base):
        dentro |= {x.rsplit(".", 1)[0].replace("/", ".").removesuffix(".__init__") for x in zipfile.ZipFile(base).namelist()}
    for nodo in ast.walk(ast.parse(fuente)):
        for m in ([a.name for a in nodo.names] if isinstance(nodo, ast.Import) else [nodo.module] if isinstance(nodo, ast.ImportFrom) else []):
            if m not in dentro and m not in sys.builtin_module_names:
                print("  aviso: %s no esta dentro del exe" % m)
    codigo = marshal.dumps(compile(fuente, "launcher.py", "exec", dont_inherit=True))
    hechos = [f for f in filas if f[0] == b"launcher" and f[4] == b"s"]
    assert len(hechos) == 1
    hechos[0][1:3] = [zlib.compress(codigo, 9), len(codigo)]
    datos, toc = b"", b""
    for nombre, d, sin, flag, tipo in filas:
        l = n + len(nombre) + 1
        l += -l % 16
        toc += struct.pack(FILA, l, len(datos), len(d), sin, flag, tipo) + nombre.ljust(l - n, b"\0")
        datos += d
    pkg = datos + toc + struct.pack(COOKIE, MAGIA, len(datos) + len(toc) + tam, len(datos), len(toc), pyver, lib)
    todo = raw[:ini] + pkg + raw[fin + tam:]
    if todo[:2] == b"MZ":
        import pefile
        pe = pefile.PE(data=todo, fast_load=True)
        pe.OPTIONAL_HEADER.CheckSum = pe.generate_checksum()
        todo = pe.write()
    open(salida, "wb").write(todo)
    os.chmod(salida, 0o755)
    print("listo:", salida, len(todo))


if __name__ == "__main__":
    main(*sys.argv[1:4])
