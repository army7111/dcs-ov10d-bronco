"""Legge le luci di un EDM v10: luci vere (LightNode), aloni (FakeOmniLightsNode, FakeSpotLightsNode) e materiali degli aloni. Il formato e' ricavato dai file del plugin ED.
Uso: python -X utf8 tools/edm_lights.py file.edm ...     oppure read(file) -> {"real": [...], "halo": [...], "mat": [...], "ends": {inizio di un nodo alone: fine}}"""
import re, struct, sys

VEC = {"float": 1, "osg::Vec2f": 2, "osg::Vec3f": 3, "osg::Vec4f": 4}


def read(fn):
    b = open(fn, "rb").read()
    if b[:3] != b"EDM" or b[3] != 10:
        raise ValueError("%s: non e' un EDM v10" % fn)
    u = lambda p: struct.unpack_from("<I", b, p)[0]
    f = lambda p, n: tuple(round(x, 4) for x in struct.unpack_from("<%df" % n, b, p))
    n = u(5)
    S = [s.decode("latin1") for s in b[9:9 + n].split(b"\0")]
    tab = 9 + n
    kinds = {S.index("model::%sProperty<%s>" % (a, k)): (d, bool(a)) for k, d in VEC.items() for a in ("", "Animated") if "model::%sProperty<%s>" % (a, k) in S}

    def prop(p):
        """(nome, valore) oppure (nome, argomento, [(argomento, valore)]) e la posizione dopo; None se in p non comincia una proprieta'"""
        if p + 8 > len(b) or u(p) not in kinds or u(p + 4) >= len(S):
            return None
        d, moving = kinds[u(p)]
        one = lambda q: f(q, d) if d > 1 else f(q, 1)[0]
        name = S[u(p + 4)]
        if not moving:
            return (name, one(p + 8)), p + 8 + 4 * d
        arg, m, q = u(p + 8), u(p + 12), p + 16
        if m > 5000:
            return None
        return (name, arg, [(round(struct.unpack_from("<d", b, q + k * (8 + 4 * d))[0], 4), one(q + k * (8 + 4 * d) + 8)) for k in range(m)]), q + m * (8 + 4 * d)

    def nodes(kind):
        """posizioni dopo il nome di ogni nodo di quel tipo"""
        if kind not in S:
            return
        for m in re.finditer(re.escape(struct.pack("<I", S.index(kind))), b[tab:]):
            p = tab + m.end()
            L = u(p) if p + 4 <= len(b) else 0
            s = b[p + 4:p + 4 + L] if 0 < L < 120 else b""
            if len(s) == L > 0 and all(31 < c < 127 for c in s):
                yield s.decode("latin1"), p + 4 + L

    real, halo, mat, ends = [], [], [], {}
    for name, p in nodes("model::LightNode"):
        start = next((q for q in range(p, p + 60) if prop(q)), None)
        if start is None:
            continue
        spot, q, vals = b[start - 5] == 1, start, []
        while x := prop(q):
            vals.append(x[0]); q = x[1]
        num = [v[1:] if len(v) > 2 else v[1] for v in vals]                   # colore, luminosita', cono esterno e interno (rad), portata. node = nodo che la porta (edm10.load): il fascio va verso il suo +X
        real.append(dict(name=name, spot=spot, node=u(p + 20), color=num[0], power=num[1], phi=num[2], reach=num[4]))
    for kind, step in (("model::FakeOmniLightsNode", 48), ("model::FakeSpotLightsNode", 77)):
        for name, q in nodes(kind):
            start = q - 8 - len(name)                                         # inizio del nodo
            q += 8
            for _ in range(min(u(q - 4), 9)):
                q += 12
            q -= 8                                                            # q + 8 = campi del nodo: materiale al secondo, numero di luci al sesto
            index, spot = u(q + 12), step == 77
            q += 12 if spot else 0                                            # lo Spot ha una direzione comune prima del conteggio
            for k in range(u(q + 28)):
                e = q + 32 + k * step
                ends[start] = e + step
                halo.append(dict(name=name, spot=spot, mat=index, pos=tuple(round(x, 3) for x in struct.unpack_from("<3d", b, e)), uv=f(e + 24, 4), size=f(e + 40, 1)[0], dir=f(e + 65, 3) if spot else None))
    if "MATERIAL_NAME" in S:
        key = struct.pack("<I", S.index("MATERIAL_NAME"))
        at = [m.start() + tab for m in re.finditer(re.escape(key), b[tab:]) if u(m.start() + tab + 4) < len(S) and S[u(m.start() + tab + 4)].startswith("fake_")]
        for p in at:
            d, tex, q = {}, [], p
            end = min([x for x in at if x > p] + [p + 1500])
            while q < min(end, len(b) - 12):
                x = prop(q)
                if x:
                    d[x[0][0]] = x[0][1:] if len(x[0]) > 2 else x[0][1]; q = x[1]
                else:
                    if u(q) == 0xffffffff and 0 < u(q + 4) < len(S): tex.append(S[u(q + 4)])
                    q += 1
            mat.append(dict(shader=S[u(p + 4)], tex=tex, **d))
    return dict(real=real, halo=halo, mat=mat, ends=ends)


if __name__ == "__main__":
    for fn in sys.argv[1:]:
        r = read(fn)
        print("==", fn)
        for k in ("real", "halo", "mat"):
            for x in r[k]: print("  ", k, x)
