"""
Passaggio finale sui materiali dell'abitacolo.
  - facce sul secondo atlante (pixel y >= 8192) -> CPT_Panel2
  - facce a tinta unita (riga dei campioni) -> CPT_Parts: texture usurate, 8 pixel per millimetro, variante consumata sugli spigoli smussati
"""
import bpy, bmesh, random
from math import radians
import panel_paint as pp
TW, TH, PXM, SIZE = 682, 1024, 8000.0, 4096        # 6 x 4 riquadri: 12 tinte, per ognuna normale e consumata


def tile(i, worn):
    k = i * 2 + worn
    return (k % 6) * TW, (k // 6) * TH


def run(C, MAT, MAT2, PARTS):
    rnd, stat = random.Random(10), [0, 0, 0]
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or MAT.name not in [m.name for m in o.data.materials if m]:
            continue
        me = o.data
        mi = [m.name if m else "" for m in me.materials].index(MAT.name)
        bm = bmesh.new(); bm.from_mesh(me)
        uv = bm.loops.layers.uv.get("UVMap")
        if not uv:
            bm.free(); continue
        two, flat = [], {}
        for f in bm.faces:
            if f.material_index != mi: continue
            u = sum(l[uv].uv.x for l in f.loops) / len(f.loops) * pp.SIZE; v = sum(l[uv].uv.y for l in f.loops) / len(f.loops) * pp.SIZE_Y
            if v >= pp.SIZE_Y: two.append(f)
            elif v < 128 and u < 12 * 128 and v >= 0: flat[f] = int(u // 128)
        if not two and not flat:
            bm.free(); continue
        names = [m.name for m in me.materials]
        idx = {}
        for m, need in ((MAT2, two), (PARTS, flat)):
            if need:
                if len(two) == len(bm.faces) or len(flat) == len(bm.faces): me.materials.clear(); idx[m.name] = 0
                else: idx[m.name] = len(me.materials)
                me.materials.append(m)
        for f in two:
            f.material_index = idx[MAT2.name]
            for l in f.loops: l[uv].uv.y = (l[uv].uv.y * pp.SIZE_Y - pp.SIZE_Y) / 4096.0
        M = o.matrix_world.copy()
        seen = set()
        for f0 in flat:
            if f0 in seen: continue
            isl, st = [], [f0]; seen.add(f0)
            while st:
                f = st.pop(); isl.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g not in seen and flat.get(g) == flat[f0]: seen.add(g); st.append(g)
            pr, box = {}, {}
            for f in isl:
                n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [(1, 2), (0, 2), (0, 1)][ax]
                pr[f] = (ax, a, b); q = box.setdefault(ax, [1e9, -1e9, 1e9, -1e9])
                for v in f.verts: q[0] = min(q[0], v.co[a]); q[1] = max(q[1], v.co[a]); q[2] = min(q[2], v.co[b]); q[3] = max(q[3], v.co[b])
            off = {}
            for ax, (a0, a1, b0, b1) in box.items():
                w, h = (a1 - a0) * PXM, (b1 - b0) * PXM; turn = w > h
                if turn: w, h = h, w
                s = min(1.0, (TW - 20) / max(w, 1e-6), (TH - 20) / max(h, 1e-6))
                off[ax] = (a0, b0, turn, s * PXM, 10 + rnd.random() * (TW - 20 - w * s), 10 + rnd.random() * (TH - 20 - h * s))
            for f in isl:
                f.material_index = idx[PARTS.name]
                worn = 0
                L = sorted((e.calc_length() for e in f.edges), reverse=True)
                if f.calc_area() / max(L[0], 1e-9) < 0.0022:      # striscia stretta tra due spigoli convessi: smusso
                    cv = 0
                    for e in f.edges:
                        if len(e.link_faces) == 2 and e.calc_length() > L[0] * 0.5:
                            ang = e.calc_face_angle_signed(0.0); cv += radians(14) < ang < radians(76)
                    worn = int(cv >= 2)
                stat[1 + worn] += 1
                tx, ty = tile(flat[f], worn); ax, a, b = pr[f]; a0, b0, turn, s, ox, oy = off[ax]
                for l in f.loops:
                    p, q = (l.vert.co[a] - a0) * s, (l.vert.co[b] - b0) * s
                    if turn: p, q = q, p
                    l[uv].uv = ((tx + ox + p) / SIZE, (ty + oy + q) / SIZE)
        stat[0] += len(two)
        bm.to_mesh(me); bm.free()
    print("FINITURA facce secondo atlante %d, parti %d, spigoli consumati %d" % tuple(stat))
