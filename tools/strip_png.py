"""Toglie dai PNG dei rendering i testi che Blender ci scrive (percorso del file, data) e l'EXIF; i pixel non cambiano.
Uso: python -X utf8 tools/strip_png.py [file o cartelle]   senza argomenti: blender/renders e docs"""
import struct, sys
from pathlib import Path

DROP = (b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME")


def strip(p):
    b = p.read_bytes(); out, i = [b[:8]], 8
    if b[:8] != b"\x89PNG\r\n\x1a\n": return False
    while i < len(b):
        n, k = struct.unpack(">I4s", b[i:i + 8]); j = i + 12 + n
        if k not in DROP: out.append(b[i:j])
        i = j
    new = b"".join(out)
    if new != b: p.write_bytes(new)
    return new != b


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    todo = [Path(a) for a in sys.argv[1:]] or [root / "blender" / "renders", root / "docs"]
    files = [f for t in todo for f in ([t] if t.is_file() else t.rglob("*.png"))]
    print("PNG ripuliti:", sum(strip(f) for f in files), "su", len(files))
