"""Elenca i nodi di visibilita' di un EDM con argomento e intervallo (da reference/dcs/06)."""
import sys, re, struct
def scan(fn):
    b = open(fn, 'rb').read()
    n = struct.unpack_from('<I', b, 5)[0]; st = b[9:9+n].split(b'\0')
    tidx = st.index(b'model::ArgVisibilityNode'); out = []
    for m in re.finditer(re.escape(struct.pack('<I', tidx)) + rb'(.)\x00\x00\x00', b, re.S):
        L = m.group(1)[0]; o = m.end(); name = b[o:o+L]
        if L > 64 or not re.fullmatch(rb'[\x20-\x7e]*', name): continue
        p = o + L
        if struct.unpack_from('<II', b, p) != (0, 0): continue
        p += 8; cnt = struct.unpack_from('<I', b, p)[0]; p += 4
        if cnt > 16: continue
        items = []
        for _ in range(cnt):
            arg, nr = struct.unpack_from('<II', b, p); p += 8
            if nr > 16 or arg > 100000: items = None; break
            items.append((arg, [struct.unpack_from('<dd', b, p + 16*k) for k in range(nr)])); p += 16*nr
        if items is not None: out.append((m.start(), name.decode(), items))
    return out
for o, n, it in scan(sys.argv[1]): print(o, repr(n), it)
