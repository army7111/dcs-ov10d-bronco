"""Elenca tipi di nodo e nomi leggibili in un file EDM (scansione dei byte, non un vero lettore)."""
import re, sys
for fn in sys.argv[1:]:
    b = open(fn, 'rb').read()
    types = {}
    for m in re.findall(rb"model::[A-Za-z]+Node", b): types[m.decode()] = types.get(m.decode(), 0) + 1
    names = []
    for m in re.finditer(rb"([\x04-\x28])\x00\x00\x00([A-Za-z][A-Za-z0-9_ .\-]{3,39})", b):
        if m.group(1)[0] == len(m.group(2)) and not m.group(2).startswith(b"model"): names.append(m.group(2).decode())
    print("==", fn.replace("\\", "/").split("/")[-1], len(b), "byte"); print("  tipi:", types); print("  nomi:", names)
