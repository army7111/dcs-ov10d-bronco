"""
Raccoglitore di solidi per cargo_bay.py. Ogni faccia porta con se' le UV in metri (sviluppo della sua superficie), la materia, il riquadro (chart) e la densita':
cosi' chiodi, scritte, trame e graffi si dipingono in scala vera (cargo_paint.py) e un solo impacchettamento finale mette tutto nell'atlante.
Punti in coordinate di Blender (X prua, Y sinistra, Z su). Le facce guardano fuori dal solido o dalla parte voluta: DCS scarta i retri.
"""
from math import sin, cos, pi, hypot
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
import bpy


STRAND = .0036                                        # passo dei fili nei fasci di cavi, metri [STIMA]: serve anche a cargo_paint.py
DENS = {"wire": 2.0, "amber": .8, "greybox": .75, "blackbox": .75, "ceil": .85, "ivory": .9}      # texel in piu' o in meno per materia: i fili dei cavi sono fini, i gusci no


def lerp(a, b, t): return a + (b - a) * t


def frame(o, x, y, z):
    """matrice coi tre assi dati (non serve destrorsa: il verso delle facce si corregge dal volume)"""
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = o
    return m


class Soup:
    def __init__(self):
        self.v, self.f = [], []                       # f = (indici, uv in metri, materia, chart, densita', liscia, oggetto)
        self.charts, self.obj, self.dens = 0, "", 1.0
        self.rivets, self.labels = [], []             # (punto, normale, raggio, oggetto), (origine, asse x, asse y, largo, alto, elenco, oggetto)

    def chart(self):
        self.charts += 1
        return self.charts - 1

    def face(self, idx, uv, kind, ch, smooth=False, dens=None):
        self.f.append((tuple(idx), [tuple(q) for q in uv], kind, ch, dens or self.dens * DENS.get(kind, 1.0), smooth, self.obj))

    def close(self, start):
        """fascia o solido aggiunto da 'start' in poi: se il volume visto dal suo centro e' negativo le facce si girano"""
        vol = 0.0
        pts = {i for f in self.f[start:] for i in f[0]}
        c = sum((self.v[i] for i in pts), Vector()) / len(pts)
        for idx, *_ in self.f[start:]:
            a = self.v[idx[0]] - c
            for i in range(1, len(idx) - 1):
                vol += a.dot((self.v[idx[i]] - c).cross(self.v[idx[i + 1]] - c))
        if vol < 0:
            for k in range(start, len(self.f)):
                f = self.f[k]
                self.f[k] = (f[0][::-1], f[1][::-1], *f[2:])

    def grid(self, rows, kind, want=None, smooth=False, closed=False, dens=None, flip=False):
        """superficie da righe di punti; want(punto medio) = verso della normale. uv: lunghezza media lungo i due versi"""
        o, n, m = len(self.v), len(rows[0]), len(rows)
        self.v += [Vector(p) for r in rows for p in r]
        cols = n + 1 if closed else n
        U = [0.0]
        for j in range(1, cols):
            U.append(U[-1] + sum((r[j % n] - r[j - 1]).length for r in rows) / m)
        W = [0.0]
        for i in range(1, m):
            W.append(W[-1] + sum((rows[i][j] - rows[i - 1][j]).length for j in range(n)) / n)
        ch = self.chart()
        for i in range(m - 1):
            for j in range(cols - 1):
                k = (j + 1) % n
                idx = [o + i * n + j, o + i * n + k, o + (i + 1) * n + k, o + (i + 1) * n + j]
                uv = [(U[j], W[i]), (U[j + 1], W[i]), (U[j + 1], W[i + 1]), (U[j], W[i + 1])]
                keep = [q for q in range(4) if (self.v[idx[q]] - self.v[idx[q - 1]]).length > 1e-6]
                if len(keep) < 3:
                    continue
                idx, uv = [idx[q] for q in keep], [uv[q] for q in keep]
                turn = flip
                if want is not None:
                    a, b, c = (self.v[idx[q]] for q in (0, 1, 2))
                    nrm = (b - a).cross(c - a)
                    if len(idx) == 4:
                        nrm = (c - a).cross(self.v[idx[3]] - b)
                    mid = sum((self.v[q] for q in idx), Vector()) / len(idx)
                    turn = nrm.dot(Vector(want(mid) if callable(want) else want)) < 0
                if turn:
                    idx, uv = idx[::-1], uv[::-1]
                self.face(idx, uv, kind, ch, smooth, dens)
        return ch

    def flat(self, pts, kind, want, dens=None, holes=()):
        """poligono piano, anche con fori, da una parte sola"""
        pts, holes = [Vector(p) for p in pts], [[Vector(p) for p in h] for h in holes]
        a = max(((pts[(i + 1) % len(pts)] - pts[i]) for i in range(len(pts))), key=lambda q: q.length).normalized()
        w = Vector(want).normalized()
        n = sum(((pts[i] - pts[0]).cross(pts[(i + 1) % len(pts)] - pts[0]) for i in range(len(pts))), Vector()).normalized()
        if n.dot(w) < 0: n = -n
        b = n.cross(a)
        allp = pts + [p for h in holes for p in h]
        o = len(self.v)
        self.v += allp
        uv = [((p - pts[0]).dot(a), (p - pts[0]).dot(b)) for p in allp]
        ch = self.chart()
        if not holes and len(pts) == 4:
            tris = [(0, 1, 2, 3)]
        else:
            flat2 = [[Vector((q[0], q[1], 0)) for q in uv[:len(pts)]]]
            k = len(pts)
            for h in holes:
                flat2.append([Vector((q[0], q[1], 0)) for q in uv[k:k + len(h)]]); k += len(h)
            tris = tessellate_polygon(flat2)
        for t in tris:
            area = sum(uv[t[i]][0] * uv[t[(i + 1) % len(t)]][1] - uv[t[(i + 1) % len(t)]][0] * uv[t[i]][1] for i in range(len(t)))
            t = tuple(t) if area > 0 else tuple(t)[::-1]
            self.face([o + i for i in t], [uv[i] for i in t], kind, ch, False, dens)
        return ch

    def prism(self, M, poly, z0, z1, kind, holes=(), smooth_holes=True, side=None, dens=None, back=True):
        """sagoma (x, y) nel piano di M estrusa da z0 a z1, con fori passanti"""
        start = len(self.f)
        n = M.to_3x3() @ Vector((0, 0, 1))
        P = lambda q, z: M @ Vector((q[0], q[1], z))
        self.flat([P(q, z1) for q in poly], kind, n * (1 if z1 > z0 else -1), dens, [[P(q, z1) for q in h] for h in holes])
        if back:
            self.flat([P(q, z0) for q in poly], kind, n * (-1 if z1 > z0 else 1), dens, [[P(q, z0) for q in h] for h in holes])
        for k, loop in enumerate([poly] + list(holes)):
            c = sum((Vector((q[0], q[1], 0)) for q in loop), Vector()) / len(loop)
            area = sum(loop[i][0] * loop[(i + 1) % len(loop)][1] - loop[(i + 1) % len(loop)][0] * loop[i][1] for i in range(len(loop)))
            ring = list(loop) if area > 0 else list(loop)[::-1]
            o = len(self.v)
            m = len(ring)
            self.v += [P(q, z) for z in (z0, z1) for q in ring]
            ch, u = self.chart(), 0.0
            det = M.to_3x3().determinant() > 0
            for i in range(m):
                j = (i + 1) % m
                L = hypot(ring[j][0] - ring[i][0], ring[j][1] - ring[i][1])
                idx = [o + i, o + j, o + m + j, o + m + i]
                uv = [(u, 0), (u + L, 0), (u + L, abs(z1 - z0)), (u, abs(z1 - z0))]
                u += L
                if (z1 > z0) != det: idx, uv = idx[::-1], uv[::-1]
                if k: idx, uv = idx[::-1], uv[::-1]
                self.face(idx, uv, side or kind, ch, bool(k) and smooth_holes, dens)
        return start

    def box(self, M, lo, hi, kind, bev=0.0, faces=None, dens=None, front=None):
        """parallelepipedo con gli spigoli smussati. faces = facce da tenere fra '+x -x +y -y +z -z'; front = (faccia, materia, densita')"""
        start = len(self.f)
        lo, hi = Vector(lo), Vector(hi)
        b = min(bev, *(abs(hi[i] - lo[i]) * .45 for i in range(3)))
        keep = faces or ('+x', '-x', '+y', '-y', '+z', '-z')
        vid = {}
        def vert(c, ax):
            """angolo c (tre segni) visto dalla faccia dell'asse ax"""
            key = (c, ax if b else 9)
            if key not in vid:
                q = Vector([(hi[i] if c[i] else lo[i]) + ((0 if i == ax or not b else b) * (-1 if c[i] else 1)) for i in range(3)])
                vid[key] = len(self.v); self.v.append(M @ q)
                loc[vid[key]] = q
            return vid[key]
        loc = {}
        def add(idx, ax, sg, ch, knd, dn):
            u, w = [(1, 2), (0, 2), (0, 1)][ax]
            self.face(idx, [(loc[i][u], loc[i][w]) for i in idx], knd, ch, False, dn)
        names = "xyz"
        ch = {}
        for ax in range(3):
            for sg in (0, 1):
                nm = "-+"[sg] + names[ax]
                if nm not in keep: continue
                knd, dn = (front[1], front[2]) if front and front[0] == nm else (kind, dens)
                ch[ax, sg] = self.chart(), knd, dn
                u, w = [i for i in range(3) if i != ax]
                cs = []
                for a, c in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    k = [0, 0, 0]; k[ax] = sg; k[u] = a; k[w] = c
                    cs.append(tuple(k))
                add([vert(c, ax) for c in cs], ax, sg, *ch[ax, sg])
        if b:
            for ax in range(3):                       # smussi lungo l'asse ax, fra le facce u e w
                u, w = [i for i in range(3) if i != ax]
                for a in (0, 1):
                    for c in (0, 1):
                        host = (u, a) if (u, a) in ch else (w, c) if (w, c) in ch else None
                        if host is None: continue
                        k0, k1 = [0, 0, 0], [0, 0, 0]
                        k0[u] = k1[u] = a; k0[w] = k1[w] = c; k1[ax] = 1
                        k0, k1 = tuple(k0), tuple(k1)
                        add([vert(k0, u), vert(k1, u), vert(k1, w), vert(k0, w)], host[0], host[1], *ch[host])
            for k in ((x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)):
                host = next(((i, k[i]) for i in range(3) if (i, k[i]) in ch), None)
                if host: add([vert(k, 0), vert(k, 1), vert(k, 2)], host[0], host[1], *ch[host])
        c = M @ ((lo + hi) / 2)                       # convesso: ogni faccia guarda via dal centro
        for k in range(start, len(self.f)):
            f = self.f[k]
            p = [self.v[i] for i in f[0]]
            if (p[1] - p[0]).cross(p[2] - p[0]).dot(sum(p, Vector()) / len(p) - c) < 0:
                self.f[k] = (f[0][::-1], f[1][::-1], *f[2:])

    def tube(self, pts, r, kind, n=8, caps=True, dens=None, r_at=None, u0=None):
        """tubo lungo una spezzata; r_at(lunghezza, totale) cambia il raggio; u0 = verso della cucitura (l'ultimo resta in self.seam: i pezzi in fila si continuano)"""
        pts = [Vector(p) for p in pts]
        start = len(self.f)
        T = [(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(len(pts))]
        u = Vector(u0) if u0 is not None else T[0].cross(Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0))).normalized()
        L = [0.0]
        for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
        rows = []
        for p, t, l in zip(pts, T, L):
            u = (u - t * u.dot(t)).normalized()
            w = t.cross(u)
            q = r_at(l, L[-1]) if r_at else r
            rows.append([p + (u * cos(2 * pi * i / n) + w * sin(2 * pi * i / n)) * q for i in range(n)])
        self.seam = u
        k = len(self.f)
        self.grid(rows, kind, None, True, True, dens)
        if kind == "wire":                            # giro intero = numero intero di fili: niente scalino sulla cucitura
            w = max(q[0] for f in self.f[k:] for q in f[1])
            g = max(round(w / STRAND), 6) * STRAND / w
            self.f[k:] = [(f[0], [(q[0] * g, q[1]) for q in f[1]], *f[2:]) for f in self.f[k:]]
        if caps:
            for row in (rows[0], rows[-1]):
                c = sum(row, Vector()) / n
                self.flat(row, kind, c - sum((q for rr in (rows[0], rows[-1]) for q in rr), Vector()) / (2 * n), dens)
        return start

    def lathe(self, o, axis, prof, kind, n=16, dens=None, smooth=True):
        """solido di rotazione: prof = [(raggio, quota lungo l'asse)], chiuso ai due capi se il raggio va a zero"""
        start = len(self.f)
        o, t = Vector(o), Vector(axis).normalized()
        u = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
        w = t.cross(u)
        rows = [[o + t * z + (u * cos(2 * pi * i / n) + w * sin(2 * pi * i / n)) * max(r, 1e-7) for i in range(n)] for r, z in prof]
        up = sum((a[0] ** 2 + a[0] * b[0] + b[0] ** 2) * (b[1] - a[1]) for a, b in zip(prof, prof[1:])) > 0
        self.grid(rows, kind, None, smooth, True, dens, flip=not up)
        for r, row in ((prof[0][0], rows[0]), (prof[-1][0], rows[-1])):
            if r > 1e-4:
                self.flat(row, kind, t * (1 if (row is rows[-1]) == up else -1), dens)
        return start

    def ribbon(self, pts, across, width, thick, kind, dens=None):
        """nastro: pts sulla mezzeria, across = verso della larghezza (vettore o funzione dell'indice)"""
        pts = [Vector(p) for p in pts]
        start = len(self.f)
        rows = []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = Vector(across(i) if callable(across) else across)
            a = (a - t * a.dot(t)).normalized() * width / 2
            n = t.cross(a).normalized() * thick / 2
            rows.append([p - a - n, p + a - n, p + a + n, p - a + n])
        self.grid(rows, kind, None, False, True, dens)
        for row in (rows[0], rows[-1]):
            self.flat(row, kind, sum(row, Vector()) / 4 - sum((q for rr in (rows[0], rows[-1]) for q in rr), Vector()) / 8, dens)

    def rivet(self, p, n, r=.0032): self.rivets.append((Vector(p), Vector(n).normalized(), r, self.obj))

    def rivet_line(self, a, b, n, pitch=.025, r=.0032):
        a, b = Vector(a), Vector(b)
        k = max(int(round((b - a).length / pitch)), 1)
        for i in range(k):
            self.rivet(a.lerp(b, (i + .5) / k), n, r)

    def label(self, o, x, y, w, h, fn): self.labels.append((Vector(o), Vector(x).normalized(), Vector(y).normalized(), w, h, fn, self.obj))

    # ------------------------------------------------------------------ uscita
    def pack(self, names, margin=.0008):
        """impacchetta in un quadrato i riquadri degli oggetti dati; ritorna {indice della faccia: uv}"""
        sel = [k for k, f in enumerate(self.f) if f[6] in names]
        me = bpy.data.meshes.new("pack")
        me.from_pydata([tuple(p) for p in self.v], [], [self.f[k][0] for k in sel])
        lay = me.uv_layers.new(name="UVMap").data
        area = {}
        for k in sel:
            uv = self.f[k][1]
            area[self.f[k][3]] = area.get(self.f[k][3], 0) + sum(uv[i - 1][0] * uv[i][1] - uv[i][0] * uv[i - 1][1] for i in range(len(uv)))
        for poly, k in zip(me.polygons, sel):
            _, uv, _, ch, dn, *_ = self.f[k]
            g = -1 if area[ch] < 0 else 1             # niente riquadri specchiati: la normale DirectX vuole u e v destrorsi
            for l, q in zip(poly.loop_indices, uv):
                lay[l].uv = (g * q[0] * dn + ch % 90 * 5, q[1] * dn + ch // 90 * 5)
        ob = bpy.data.objects.new("pack", me)
        bpy.context.scene.collection.objects.link(ob)
        for o in bpy.context.selected_objects: o.select_set(False)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', scale=True, margin_method='FRACTION', margin=margin, shape_method='CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT')
        lay = me.uv_layers["UVMap"].data
        out = {k: [tuple(lay[l].uv) for l in poly.loop_indices] for poly, k in zip(me.polygons, sel)}
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        return out

    def objects(self, uvs, mats, parents=None):
        """un oggetto per nome, con le UV finali"""
        made = {}
        for name in dict.fromkeys(f[6] for f in self.f):
            fs = [k for k, f in enumerate(self.f) if f[6] == name]
            used = sorted({i for k in fs for i in self.f[k][0]})
            new = {q: i for i, q in enumerate(used)}
            me = bpy.data.meshes.new(name)
            me.from_pydata([tuple(self.v[q]) for q in used], [], [[new[i] for i in self.f[k][0]] for k in fs])
            lay = me.uv_layers.new(name="UVMap").data
            for poly, k in zip(me.polygons, fs):
                poly.use_smooth = self.f[k][5]
                for l, q in zip(poly.loop_indices, uvs[k]):
                    lay[l].uv = q
            me.set_sharp_from_angle(angle=.9)
            me.materials.append(mats(name))
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            made[name] = ob
        return made
