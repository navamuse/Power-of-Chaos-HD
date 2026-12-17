#!/usr/bin/env python3
"""
Genera cartas.json con los datos de las cartas de Power of Chaos: Joey the Passion.

Lee las tablas card_*.bin que están dentro de Data.dat (carpeta bin#/ o donde las hayas extraído).

Uso:
  py joey_cartas_json.py CARPETA_CON_LOS_card_*.bin cartas.json [list_card.txt]
  (con list_card.txt cada carta recibe "archivo": nombre del BMP de su imagen, p. ej. "mrd061")

Qué decodifica (verificado con cartas conocidas):
  nombre y descripción en 6 idiomas, contraseña (password), pack,
  ATK, DEF, nivel, atributo, tipo de monstruo, bandera de efecto.
Qué queda SIN decodificar todavía (se guarda en bruto en 'prop_raw'):
  subtipo exacto de magias/trampas, y detalles de fusión/ritual.
El número 'imagen' coincide con el número de list_card.txt (0001...).
"""
import json, os, struct, sys

LANGS = ["eng", "spa", "fra", "ger", "ita", "jpn"]
N = 1115  # cartas (el juego usa índice par de 2230 posiciones)

ATTR = {0: None, 1: "LIGHT", 2: "DARK", 3: "WATER", 4: "FIRE", 5: "EARTH", 6: "WIND"}
# código = bits 19-24 de prop; el bit más bajo del código varía (fusión/ritual/otros), por eso se usa code & ~1
TYPE = {2: "Dragon", 4: "Zombie", 6: "Fiend", 8: "Pyro", 10: "Sea Serpent", 12: "Rock",
        14: "Machine", 16: "Fish", 18: "Dinosaur", 20: "Insect", 22: "Beast",
        24: "Beast-Warrior", 26: "Plant", 28: "Aqua", 30: "Warrior", 32: "Winged Beast",
        34: "Fairy", 36: "Spellcaster", 38: "Thunder", 40: "Reptile"}

def rd(folder, name):
    with open(os.path.join(folder, name), "rb") as f:
        return f.read()

def txt(b, enc):
    return b.split(b"\0")[0].decode(enc, "replace").strip()

def desc_offset(v):
    b = list(struct.pack("<I", v))
    while len(b) > 1 and b[-1] == 0x20:   # relleno con espacios en los bytes altos
        b.pop()
    return int.from_bytes(bytes(b), "little")

def read_list_card(path):
    """list_card.txt: '//\\tNombre', '//\\tNNNN:[xxxx]', 'ARCHIVO.bmp'.
    Devuelve {numero: ('archivo', id_mazo)}; id_mazo es el numero entre corchetes (el que usan los .ydc)."""
    res = {}
    cur = None
    cur_id = None
    with open(path, "r", encoding="shift_jis", errors="replace") as f:
        for line in f:
            line = line.strip()
            if line.startswith("//"):
                body = line[2:].strip()
                if len(body) > 5 and body[:4].isdigit() and body[4] == ":":
                    cur = int(body[:4])
                    cur_id = int(body[6:10]) if body[5] == "[" and body[6:10].isdigit() else None
            elif line.lower().endswith(".bmp") and cur is not None:
                res[cur] = (os.path.splitext(line)[0].lower(), cur_id)
                cur = None
    return res

def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    folder, out = sys.argv[1], sys.argv[2]
    archivos = read_list_card(sys.argv[3]) if len(sys.argv) == 4 else {}
    prop = rd(folder, "card_prop.bin"); pw = rd(folder, "card_pass.bin"); pk = rd(folder, "card_pack.bin")
    names, descs = {}, {}
    for L in LANGS:
        enc = "shift_jis" if L == "jpn" else "latin1"
        nb = rd(folder, f"card_name{L}.bin"); db = rd(folder, f"card_desc{L}.bin")
        ix = struct.unpack("<%dI" % (len(rd(folder, f"card_indx{L}.bin")) // 4), rd(folder, f"card_indx{L}.bin"))
        names[L] = [txt(nb[c*64:c*64+32], enc) for c in range(N)]
        descs[L] = []
        for c in range(N):
            o = desc_offset(ix[c]) if c < len(ix) else 0
            descs[L].append(txt(db[o:o+2000], enc) if o < len(db) else "")
    cards = []
    for c in range(N):
        if not names["eng"][c]:
            continue
        w = struct.unpack_from("<I", prop, c*4)[0]
        code = (w >> 19) & 63
        attr = ATTR.get(w >> 29)
        monster = (code & ~1) in TYPE and attr is not None
        card = {
            "imagen": c,
            "archivo": archivos[c][0] if c in archivos else None,
            "id_mazo": archivos[c][1] if c in archivos else None,
            "nombre": {L: names[L][c] for L in LANGS},
            "descripcion": {L: descs[L][c] for L in LANGS},
            "password": pw[c*4:c*4+4].hex() if pw[c*4:c*4+4] != b"\xff\xff\xff\xff" else None,
            "pack": pk[c*2] if c*2 < len(pk) else None,
            "prop_raw": f"{w:08x}",
        }
        if monster:
            card.update({"clase": "monstruo", "atk": ((w >> 9) & 511) * 10, "def": (w & 511) * 10,
                         "nivel": (w >> 25) & 15, "atributo": attr, "tipo": TYPE[code & ~1],
                         "efecto": bool((w >> 18) & 1), "codigo_tipo": code})
        else:
            # atributo 0 = magia (marco verde), 1 = trampa (marco rosa), 2 = dioses egipcios
            clase = {0: "magia", 1: "trampa"}.get(w >> 29, "otro")
            card.update({"clase": clase, "codigo_tipo": code, "bit18": (w >> 18) & 1})
        cards.append(card)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(cards, f, ensure_ascii=False, indent=1)
    m = sum(1 for x in cards if x["clase"] == "monstruo")
    print(f"{len(cards)} cartas ({m} monstruos decodificados) -> {out}")

if __name__ == "__main__":
    main()
