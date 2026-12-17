"""Convierte una copia original de Joey the Passion a la carpeta `PoC Data/resources`
que espera el port de Shinigamy19 (power-of-chaos-port). Su importador `pocx` no es
publico: este formato se dedujo leyendo el codigo GDScript del port.

Uso: python poc_convert.py --data Data.dat --voice Voice.dat --exe Joey_Pc.exe --out "PoC Data/resources"
Requiere: Pillow, pefile y la carpeta android/tools/pocextract del repo (MIT) en --pocextract.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import struct
import sys
import tempfile
from pathlib import Path

from PIL import Image

# Colores clave puros que el original usa de fondo transparente (pixel superior izquierdo).
KEY_COLORS = {(0, 255, 0), (255, 0, 0), (255, 0, 255), (85, 255, 0), (141, 179, 40)}
TEXT_LANGS = ["eng", "spa", "ger", "fra", "ita", "jpn"]
NAME_SIZE = 64


def bmp_to_png(src: Path, dst: Path, keyed: bool) -> None:
    im = Image.open(src).convert("RGB")
    if keyed:
        key = im.getpixel((0, 0))
        if key in KEY_COLORS:
            rgba = im.convert("RGBA")
            data = [(r, g, b, 0) if (r, g, b) == key else (r, g, b, 255) for r, g, b, _ in rgba.getdata()]
            rgba.putdata(data)
            rgba.save(dst)
            return
    im.save(dst)


def yga_to_png(src: Path, dst: Path, yga) -> None:
    w, h, bgra = yga.decode_yga(src.read_bytes())
    dst.write_bytes(yga.encode_png(w, h, bgra))


def layout_json(raw: bytes) -> dict:
    entries = []
    for n, line in enumerate(raw.split(b"\n")):
        line = line.rstrip(b"\r")
        code, _, comment = line.partition(b"//")
        tokens = [t for t in re.split(rb"[\t ]+", code.strip()) if t]
        if not tokens:
            continue
        resource = tokens[0].decode("cp932", "replace")
        value = tokens[1].decode("ascii", "replace") if len(tokens) > 1 else None
        if re.fullmatch(r"-?\d+,?", resource):
            # Linea solo numerica (listas de mazo): sin recurso.
            value, resource = resource.rstrip(","), None
        entries.append({"line": n, "resource": resource, "value": value,
                        "comment": comment.decode("cp932", "replace").strip()})
    return {"entries": entries}


def convert_tree(src: Path, dst: Path, yga, keyed: bool) -> int:
    count = 0
    for f in src.rglob("*"):
        if f.is_dir() or f.name.lower().endswith(".db"):
            continue
        rel = f.relative_to(src)
        target = dst / Path(*[p.lower() for p in rel.parts])
        target.parent.mkdir(parents=True, exist_ok=True)
        ext = f.suffix.lower()
        try:
            if ext == ".bmp":
                bmp_to_png(f, target.with_suffix(".png"), keyed)
            elif ext == ".yga":
                yga_to_png(f, target.with_suffix(".png"), yga)
            elif ext == ".txt":
                shutil.copyfile(f, target)
                raw = f.read_bytes()
                (target.parent / (target.stem + ".layout.json")).write_text(
                    json.dumps(layout_json(raw), ensure_ascii=False), encoding="utf-8")
            else:
                shutil.copyfile(f, target)
            count += 1
        except Exception as exc:  # una imagen rota no debe frenar el resto
            print("aviso:", rel, exc)
    return count


def u16s(path: Path) -> list[int]:
    b = path.read_bytes()
    return list(struct.unpack(f"<{len(b) // 2}H", b[: len(b) // 2 * 2]))


def u32s(path: Path) -> list[int]:
    b = path.read_bytes()
    return list(struct.unpack(f"<{len(b) // 4}I", b[: len(b) // 4 * 4]))


def decode_text(raw: bytes, lang: str) -> str:
    for enc in (["utf-8", "cp932"] if lang == "jpn" else ["utf-8", "cp1252", "latin-1"]):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("latin-1")


def blob_strings(index: Path, text: Path, count: int, lang: str) -> list[str]:
    offsets = u32s(index)
    blob = text.read_bytes()
    out = []
    for i in range(min(count, len(offsets))):
        o = offsets[i]
        end = blob.find(b"\0", o)
        out.append(decode_text(blob[o:end if end >= 0 else len(blob)], lang) if o < len(blob) else "")
    return out


def card_images(list_card: Path) -> dict[int, str]:
    out, pending = {}, None
    for line in list_card.read_bytes().decode("cp932", "replace").splitlines():
        v = line.strip()
        m = re.match(r"^//\s*(\d+):\[", v)
        if m:
            pending = int(m.group(1))
            continue
        if not v or v.startswith("//"):
            continue
        if pending is not None:
            out[pending] = v
            pending = None
    return out


def build_cards(bin_dir: Path, list_card: Path) -> list[dict]:
    ids = u16s(bin_dir / "card_id.bin")
    props = u32s(bin_dir / "card_prop.bin")
    packs = u16s(bin_dir / "card_pack.bin")
    passes = u32s(bin_dir / "card_pass.bin") if (bin_dir / "card_pass.bin").exists() else []
    images = card_images(list_card) if list_card.exists() else {}
    count = len(ids)
    names, descs = {}, {}
    for lang in TEXT_LANGS:
        blob = (bin_dir / f"card_name{lang}.bin").read_bytes()
        names[lang] = [decode_text(blob[i * NAME_SIZE:(i + 1) * NAME_SIZE].split(b"\0")[0], lang).strip()
                       for i in range(count)]
        descs[lang] = blob_strings(bin_dir / f"card_indx{lang}.bin", bin_dir / f"card_desc{lang}.bin", count, lang)
    cards = []
    for i, cid in enumerate(ids):
        if cid == 0xFFFF or i >= len(props):
            continue
        prop = props[i]
        type_id = (prop >> 20) & 0x1F
        category = "trap" if type_id == 21 else "spell" if type_id == 22 else "monster"
        card = {
            "index": i,
            "internal_id": cid,
            "image": images.get(i) if images.get(i, "").lower() != "card_ura.bmp" else None,
            "names": {l: names[l][i] for l in TEXT_LANGS},
            "descriptions": {l: descs[l][i] if i < len(descs[l]) else "" for l in TEXT_LANGS},
            "pack": packs[i] if i < len(packs) else 0,
            "category": category,
            "type_id": type_id,
            "password": passes[i] if i < len(passes) else 0,
        }
        if category == "monster":
            card.update({
                "monster_kind": ["normal", "effect", "fusion", "ritual"][(prop >> 18) & 3],
                "level": (prop >> 25) & 0xF,
                "attribute": (prop >> 29) & 7,
                "atk": ((prop >> 9) & 0x1FF) * 10,
                "defense": (prop & 0x1FF) * 10,
            })
        else:
            card.update({"atk": 0, "defense": 0, "level": 0, "attribute": 0})
        cards.append(card)
    return cards


def ydc_json(raw: bytes) -> dict:
    p, out = 8, {}
    for zone in ("main", "fusion", "side"):
        n = struct.unpack_from("<H", raw, p)[0]
        p += 2
        out[zone] = list(struct.unpack_from(f"<{n}H", raw, p))
        p += 2 * n
    return out


def deck_txt_json(raw: bytes) -> dict:
    nums = [int(m) for m in re.findall(rb"^\s*(\d+)\s*,", raw, re.M)]
    out, p = {}, 0
    for zone in ("main", "fusion", "side"):
        n = nums[p]
        out[zone] = nums[p + 1:p + 1 + n]
        p += 1 + n
    return out


def memory_image(exe: Path) -> bytes:
    import pefile
    pe = pefile.PE(str(exe))
    base, end = 0x5DA000, 0xA5E000
    img = bytearray(end - base)
    for s in pe.sections:
        va = pe.OPTIONAL_HEADER.ImageBase + s.VirtualAddress
        data = s.get_data()
        lo, hi = max(va, base), min(va + len(data), end)
        if lo < hi:
            img[lo - base:hi - base] = data[lo - va:hi - va]
    return bytes(img)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--voice", action="append", default=[], help="Voice.dat (espanol y/o ingles); se puede repetir")
    ap.add_argument("--exe", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pocextract", required=True, help="carpeta que contiene el paquete pocextract")
    ap.add_argument("--work", default="")
    a = ap.parse_args()
    sys.path.insert(0, a.pocextract)
    from pocextract import dat, yga  # noqa: E402

    out = Path(a.out)
    work = Path(a.work or tempfile.mkdtemp())
    raw, vraw = work / "data_raw", work / "voice_raw"
    if not (raw / "bin#").exists():
        dat.extract(a.data, raw)
    for i, voice in enumerate(a.voice):
        target = vraw / str(i)
        if not target.exists():
            dat.extract(voice, target)

    print("arte y scripts de Joey...")
    convert_tree(raw / "j", out / "joey", yga, keyed=True)
    print("cartas...")
    convert_tree(raw / "card", out / "common" / "card", yga, keyed=False)
    convert_tree(raw / "mini", out / "common" / "mini", yga, keyed=False)
    convert_tree(raw / "cursor", out / "common" / "cursor", yga, keyed=True)
    shutil.copytree(raw / "bin#", out / "common" / "bin", dirs_exist_ok=True)

    db = out / "common" / "db"
    db.mkdir(parents=True, exist_ok=True)
    cards = build_cards(raw / "bin#", raw / "card" / "list_card.txt")
    (db / "cards.json").write_text(json.dumps(cards, ensure_ascii=False), encoding="utf-8")
    for lang in TEXT_LANGS:
        idx = raw / "bin#" / f"dlg_indx{lang}.bin"
        n = len(u32s(idx))
        (db / f"dlg_{lang}.json").write_text(json.dumps(
            blob_strings(idx, raw / "bin#" / f"dlg_text{lang}.bin", n, lang), ensure_ascii=False), encoding="utf-8")

    files = out / "joey" / "file"
    for ydc in files.glob("*.ydc"):
        (files / (ydc.stem + ".json")).write_text(json.dumps(ydc_json(ydc.read_bytes())))
    starter = deck_txt_json((raw / "j" / "file" / "deck_j.txt").read_bytes())
    for name in ("starter_deck", "rival_deck"):
        (files / f"{name}.json").write_text(json.dumps(starter))

    (out / "common" / "duel").mkdir(parents=True, exist_ok=True)
    (out / "common" / "duel" / "joey_image.bin").write_bytes(memory_image(Path(a.exe)))

    # Clave verde de Joey HD (las caras de Joey usan varios verdes: (0,255,6), (0,255,12), (11,246,0)...)
    sys.path.insert(0, str(Path(__file__).parent))
    import fix_green
    print("clave verde:", len(fix_green.run(str(out))), "imagenes")

    print("voces...")
    languages = []
    for extracted in sorted(vraw.iterdir()) if vraw.exists() else []:
        for voice_root in extracted.iterdir():   # joey/
            if not voice_root.is_dir():
                continue
            for lang_dir in voice_root.iterdir():
                if lang_dir.is_dir():
                    letter = {"spanish": "s", "english": "e"}.get(lang_dir.name.lower(), lang_dir.name[:1])
                    shutil.copytree(lang_dir, out / "joey" / "voice" / letter, dirs_exist_ok=True)
                    if letter not in languages:
                        languages.append(letter)
    if not languages:
        languages = ["s"]
    (out / "voice_manifest.json").write_text(json.dumps({"games": {"joey": {"languages": languages, "default": languages[0]}}}))
    (out / "inventory.json").write_text(json.dumps({"games": {"joey": {"source": "converted"}}}, indent=1))
    print("listo:", out, len(cards), "cartas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
