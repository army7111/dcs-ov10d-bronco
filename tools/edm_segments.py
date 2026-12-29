"""Cerca i SegmentsNode in un EDM e ne stampa nome e segmenti (lettura euristica dei byte).
Struttura osservata: <uint32 indice tipo> <uint32 lunghezza nome> <nome> ... <uint32 n> poi n*6 float32."""
import re, struct, sys
for fn in sys.argv[1:]:
    b = open(fn, 'rb').read()
    print("==", fn.replace("\\", "/").split("/")[-1])
    for m in re.finditer(rb"([\x04-\x28])\x00\x00\x00([A-Za-z][A-Za-z0-9_ .\-]{3,39})", b):
        if m.group(1)[0] != len(m.group(2)): continue
        name = m.group(2).decode(); end = m.end()
        # prova: dopo il nome, entro 64 byte, un contatore n seguito da n*6 float plausibili
        for off in range(end, end + 64, 4):
            n = struct.unpack_from("<I", b, off)[0]
            if not (1 <= n <= 400) or off + 4 + n * 24 > len(b): continue
            f = struct.unpack_from("<%df" % (n * 6), b, off + 4)
            if all(abs(x) < 40 and (x == 0 or abs(x) > 1e-4) for x in f) and any(abs(x) > 0.05 for x in f):
                xs, ys, zs = f[0::3], f[1::3], f[2::3]
                print("  %-22s off+%d n=%d  bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f%s" % (name, off - end, n, min(xs), max(xs), min(ys), max(ys), min(zs), max(zs),
                      ("  seg " + " ".join("%.3f" % v for v in f[:6])) if n <= 2 else ""))
                break
