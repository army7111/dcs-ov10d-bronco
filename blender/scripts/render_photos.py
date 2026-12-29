"""
Fotografie del modello, col cielo e il mare o il piazzale: blender/renders/amici e blender/renders/27_dicembre. Le usano README, copertina e capitoli del manuale
(tools/make_manual_photos.py le ritaglia).

    python -X utf8 blender/scripts/render_photos.py                      tutte
    python -X utf8 blender/scripts/render_photos.py --solo virata s3     solo queste (nomi di FOTO)
    python -X utf8 blender/scripts/render_photos.py --bozza CARTELLA     prova veloce, piccola, in una cartella a parte
    altre opzioni: --thread N (norma 10), --gpu (Cycles sulla scheda video: non con DCS aperto), --blender ESEGUIBILE (o variabile BLENDER)

Lo stesso file gira due volte, come tools/make_manual_figures.py: fuori lancia Blender e salva i JPG senza metadati, dentro apre ov10d_exterior.blend o
ov10d_cockpit.blend (non li salva mai), mette gli argomenti di animazione, inquadra e rende con Cycles.
In volo: carrello su e dischi sfumati delle eliche (prop_blur.py). Vampe, vetri rotti e piloni alari scarichi non si vedono, come in DCS.
"""
import os, re, sys
from math import radians

P = lambda s, y, h: (5.0 - s, y, h - 1.90)                       # stazione, laterale (+ a sinistra), quota -> assi di Blender
EYE = P(2.36, 0, 2.19)                                           # occhio del pilota: build_cockpit.py

# strumenti e comandi in volo a 180 nodi, motori al 100%: argomento -> valore; quelli che mancano valgono 0
CABINA = {100: .338, 101: .499, 102: .2, 180: .95, 181: .95, 104: .022, 105: .016, 106: .167, 107: .878, 108: .933, 109: .163, 110: .419, 111: .419, 112: .829, 113: .829, 114: .778, 115: .778,
          116: .728, 117: .357, 118: .5, 119: .5, 120: .797, 123: .733, 124: .855, 125: .264, 126: .357, 127: .357, 129: .331, 134: .575, 135: .575, 136: 1, 137: 1, 174: 1, 175: 1,
          204: 1, 219: 1, 221: 1, 223: 1, 224: 1, 225: 1, 228: .5, 230: 1, 235: -1, 238: 1, 248: 1, 249: 1, 250: 1, 252: 1, 261: 1, 270: .2, 271: 1, 272: 1, 274: .5, 275: .15, 276: .5, 277: .5,
          278: .5, 281: .7, 282: 1, 283: .7, 284: .7, 289: 1, 290: .2, 291: .9, 292: .9, 293: .2, 306: .1, 308: .1, 309: 2 / 3, 310: .5, 311: .3, 313: .5, 316: 8 / 17, 317: .5, 321: .5,
          322: 1 / 3, 323: .5, 324: 1, 325: .1, 326: .6, 327: .8, 328: .8, 344: .05, 345: .05, 346: 1, 354: .167, 356: .7, 357: 1, 361: 1 / 3, 362: 1 / 7, 366: .3, 368: .3,
          521: .3, 524: .5, 525: .3, 528: .5, 529: .3, 532: .5, 540: .3, 541: .9}      # frequenze: FM 30.05, HF 3.900
TERRA = {0: 1, 3: 1, 5: 1, 1: .72, 4: .74, 6: .74}               # carrello giu', ammortizzatori col peso dell'aereo

FOTO = {}


def foto(nome, file, cam, mira, focale, sole, quota=0, assetto=(0, 0, 0), args=None, modello="exterior", larga=2560, campioni=160, riflesso=5):
    """file: {percorso sotto blender/renders: esposizione}; sole: elevazione e azimut in gradi; assetto: rollio, beccheggio, prua; quota: metri sul mare, 0 = sul piazzale;
    riflesso: watt della luce che schiarisce il cruscotto (solo abitacolo)"""
    FOTO[nome] = dict(file=file, cam=cam, mira=mira, focale=focale, sole=sole, quota=quota, assetto=assetto, args=args or {}, modello=modello, larga=larga, campioni=campioni, riflesso=riflesso)


foto("da_dietro", {"amici/1_da_dietro": .45}, (-14.5, 10.2, 7.0), (-1.4, .2, .5), 44, (24, 290), 600, (16, -5, 0))
foto("controluce", {"amici/2_controluce": .95}, (15, 10.5, -2.2), (-.3, .15, .35), 47, (5, 233), 350, (-14, -6, 0))
foto("virata", {"amici/3_virata": .45, "27_dicembre/in_virata": 0}, (3.5, -21, -1.2), (-1.0, 0, .95), 41, (20, 150), 500, (-32, -9, 0))
foto("a_terra", {"amici/4_a_terra": .45, "27_dicembre/a_terra": .3}, (13.4, 8.2, -1.0), (-.15, .35, .0), 41, (11, 62), args=TERRA)
foto("porte_aperte", {"27_dicembre/porte_aperte": .5}, (9.5, 4.6, .9), (1.6, .1, .3), 45, (24, 70), args={**TERRA, 38: 1, 86: 1, 87: 1}, larga=1920)
foto("portellone", {"27_dicembre/portellone_carico": .5}, (-9.0, -1.6, .3), (-1.5, .1, -.2), 38, (24, 115), args={**TERRA, 38: 1, 86: 1, 87: 1}, larga=1920)
foto("abitacolo", {"amici/5_abitacolo": .9, "27_dicembre/abitacolo": 1.0}, EYE, P(1.63, 0, 1.93), 17, (16, 125), 350, args=CABINA, modello="cockpit", riflesso=16)
for nome, file, cam, mira, focale, sole in (
        ("s1", "1_posto_pilota", EYE, P(1.63, 0, 1.97), 17, (34, 215)), ("s2", "2_cruscotto", P(2.30, 0, 2.10), P(1.63, 0, 1.865), 25, (34, 215)),
        ("s3", "3_radio_e_strumenti", P(2.06, .12, 2.06), P(1.63, .19, 1.885), 27, (34, 215)), ("s4", "4_manette_console_sinistra", P(2.36, -.05, 2.17), P(1.98, .27, 1.62), 23, (34, 215)),
        ("s5", "5_console_destra", P(2.36, .05, 2.17), P(1.98, -.27, 1.60), 23, (40, 145)), ("s6", "6_posto_osservatore", P(3.62, 0, 2.28), P(2.85, 0, 1.93), 18, (34, 215)),
        ("s7", "7_mirino_e_flir", P(2.20, -.03, 2.16), P(1.63, .02, 2.09), 27, (34, 215)), ("s8", "8_motori_e_spie", P(2.02, -.10, 2.00), P(1.63, -.17, 1.83), 30, (34, 215))):
    foto(nome, {"27_dicembre/cockpit/" + file: 1.3}, cam, mira, focale, sole, 760, args=CABINA, modello="cockpit", larga=1920, riflesso=9)


# ================================================================== dentro Blender
def nodi(albero):
    """crea un nodo, imposta gli ingressi e li collega: n(tipo, {ingresso: valore o uscita}, attributo=...)"""
    def n(tipo, ingressi=None, **attributi):
        q = albero.nodes.new("ShaderNode" + tipo)
        for k, v in attributi.items(): setattr(q, k, v)
        for k, v in (ingressi or {}).items():
            if hasattr(v, "is_output"): albero.links.new(v, q.inputs[k])
            else: q.inputs[k].default_value = v
        return q
    return n


def cielo(scena, sole, quota):
    """cielo fisico con nuvole di rumore, piu' rade verso l'orizzonte"""
    import bpy
    w = bpy.data.worlds.new("cielo")
    scena.world, w.use_nodes = w, True
    n, fondo = nodi(w.node_tree), w.node_tree.nodes["Background"]
    aria = n("TexSky", sky_type='NISHITA', sun_elevation=radians(sole[0]), sun_rotation=radians(sole[1]), sun_size=radians(1.2), sun_intensity=.55, altitude=quota, dust_density=1.0, air_density=1.2).outputs[0]
    v = n("SeparateXYZ", {0: n("TexCoord").outputs["Generated"]}).outputs
    z = n("Math", {0: v[2], 1: .10}, operation='ADD').outputs[0]
    piano = n("CombineXYZ", {i: n("Math", {0: v[i], 1: z}, operation='DIVIDE').outputs[0] for i in (0, 1)}).outputs[0]
    rumore = n("TexNoise", {"Vector": piano, "Scale": .75, "Detail": 9, "Roughness": .58, "Distortion": .4}).outputs[0]
    r = n("ValToRGB", {0: rumore})
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .50, .74
    basso = n("MapRange", {0: v[2], "From Min": 0, "From Max": .12}).outputs[0]
    quanto = n("Math", {0: n("Math", {0: r.outputs[0], 1: basso}, operation='MULTIPLY').outputs[0], 1: .75}, operation='MULTIPLY').outputs[0]
    chiaro = n("MixRGB", {0: 1, 1: aria, 2: (1.9, 1.65, 1.5, 1)}, blend_type='MULTIPLY').outputs[0]
    chiaro = n("MixRGB", {0: 1, 1: chiaro, 2: (.5, .42, .38, 1)}, blend_type='ADD').outputs[0]
    chiaro = n("MixRGB", {0: 1, 1: chiaro, 2: (9, 7.5, 6.5, 1)}, blend_type='DARKEN').outputs[0]
    w.node_tree.links.new(n("MixRGB", {0: quanto, 1: aria, 2: chiaro}).outputs[0], fondo.inputs[0])
    fondo.inputs[1].default_value = .16


def suolo(quota):
    """mare a -quota metri, oppure lastre di cemento sotto le ruote"""
    import bpy
    m = bpy.data.materials.new("suolo")
    m.use_nodes = True
    n, p, l = nodi(m.node_tree), m.node_tree.nodes["Principled BSDF"], m.node_tree.links
    xy = n("TexCoord").outputs["Object"]
    if quota:
        p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value, p.inputs["IOR"].default_value = (.006, .022, .032, 1), .16, 1.33
        onda = None
        for scala, forza, alta in ((.012, .55, 14), (.07, .45, 2.2), (.4, .35, .35)):
            i = {"Strength": forza, "Distance": alta, "Height": n("TexNoise", {"Vector": xy, "Scale": scala, "Detail": 5}).outputs[0]}
            onda = n("Bump", {**i, "Normal": onda} if onda else i).outputs[0]
        l.new(onda, p.inputs["Normal"])
    else:
        macchie = n("TexNoise", {"Vector": xy, "Scale": .35, "Detail": 12, "Roughness": .7}).outputs[0]
        r = n("ValToRGB", {0: macchie})
        for e, pos, col in zip(r.color_ramp.elements, (.35, .68), ((.10, .098, .092, 1), (.27, .26, .24, 1))): e.position, e.color = pos, col
        lastre = n("TexBrick", {"Vector": xy, "Scale": 1, "Brick Width": 6, "Row Height": 6, "Mortar Size": .02, "Color1": (1, 1, 1, 1), "Color2": (.88, .88, .88, 1), "Mortar": (.25, .25, .25, 1)}, offset=0)
        l.new(n("MixRGB", {0: 1, 1: r.outputs[0], 2: lastre.outputs[0]}, blend_type='MULTIPLY').outputs[0], p.inputs["Base Color"])
        l.new(n("MapRange", {0: macchie, "To Min": .45, "To Max": .9}).outputs[0], p.inputs["Roughness"])
        l.new(n("Bump", {"Strength": .25, "Distance": .01, "Height": n("TexNoise", {"Vector": xy, "Scale": 60, "Detail": 4}).outputs[0]}).outputs[0], p.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=60000 if quota else 4000, location=(0, 0, -quota if quota else -1.9))
    o = bpy.context.object
    o.data.materials.append(m)
    return o


def vesti(cartella):
    """il .blend dell'esterno ha solo i colori: qui anche ruvidita', metallo e normali che DCS legge dalle _roughmet e _normal (verde DirectX)"""
    import bpy
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        t = m.node_tree
        p = next((q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'), None)
        im = next((q.image for q in t.nodes if q.type == 'TEX_IMAGE' and q.image and q.image.filepath.endswith("_diff.png")), None)
        if not p or not im or any(q.type == 'NORMAL_MAP' for q in t.nodes): continue
        n, base = nodi(t), os.path.basename(im.filepath.replace("\\", "/"))[:-9]
        def canali(suffisso):
            f = os.path.join(cartella, base + suffisso + ".png")
            if not os.path.exists(f): return None
            q = n("TexImage", image=bpy.data.images.load(f, check_existing=True))
            q.image.colorspace_settings.name = 'Non-Color'
            return n("SeparateColor", {0: q.outputs[0]}).outputs
        if c := canali("_roughmet"):
            t.links.new(c[1], p.inputs["Roughness"]); t.links.new(c[2], p.inputs["Metallic"])
        if c := canali("_normal"):
            verde = n("Math", {0: 1.0, 1: c[1]}, operation='SUBTRACT').outputs[0]
            t.links.new(n("NormalMap", {"Color": n("CombineColor", {0: c[0], 1: verde, 2: c[2]}).outputs[0]}).outputs[0], p.inputs["Normal"])


def in_blender(progetto, lavoro, bozza, gpu, nomi):
    import bpy
    from mathutils import Vector as V
    s = bpy.context.scene
    s.frame_set(100)
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA') or o.name == "Ground": bpy.data.objects.remove(o)
    esterno = "Fuselage" in bpy.data.objects
    anim = []
    for o in bpy.data.objects:                                  # le azioni si leggono a mano: un argomento per volta, al valore voluto
        a = o.animation_data and o.animation_data.action
        if a and (m := re.match(r"(\d+)_", a.name)):
            a.use_fake_user = True
            anim.append((int(m[1]), o, a))
            o.animation_data_clear()
    via = ("Flash_", "CanopyBreak_", "WingPylon", "CONN_", "SIT_POINT") if esterno else ("CanopyBreak_",)
    for o in bpy.data.objects:
        if o.name.startswith(via) or not esterno and o.name == "Canopy": o.hide_render = True          # dall'interno il tetto di vetro vela tutto
    pale, dischi = [[o for o in bpy.data.objects if o.name.startswith(k)] for k in ("Prop_", "PropBlur")]
    radice = bpy.data.objects.new("assetto", None)
    s.collection.objects.link(radice)
    for o in bpy.data.objects:
        if o.parent is None and o is not radice: o.parent = radice
    if esterno: vesti(os.path.join(progetto, "blender", "textures"))

    c = bpy.data.cameras.new("foto")
    cam = bpy.data.objects.new("foto", c)
    s.collection.objects.link(cam)
    s.camera, c.clip_start, c.clip_end = cam, .05 if esterno else .02, 1e5
    r = s.render
    r.engine, r.image_settings.file_format, r.use_motion_blur, r.film_transparent = 'CYCLES', 'PNG', False, False
    s.cycles.device, s.cycles.use_denoising, s.cycles.transparent_max_bounces, s.cycles.sample_clamp_indirect = 'CPU', True, 24, 6
    s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold = True, .015
    if gpu:
        pf = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA', 'HIP'):
            try: pf.compute_device_type = t
            except TypeError: continue
            pf.get_devices()
            if any(d.type == t for d in pf.devices): break
        for d in pf.devices: d.use = d.type != 'CPU'
        s.cycles.device = 'GPU'
    s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    luce, terreno = None, None
    for nome in nomi:
        f = FOTO[nome]
        for n, o, a in anim:
            for q in a.fcurves:
                if q.data_path != "VISIBLE": getattr(o, q.data_path)[q.array_index] = q.evaluate(100 + 100 * f["args"].get(n, 0))
        volo = bool(f["quota"])
        for o in pale: o.hide_render = volo
        for o in dischi: o.hide_render = not volo
        if esterno and not volo:                                # eliche ferme, non tutte e due allo stesso angolo
            for lato, verso in (("L", 1), ("R", -1)): bpy.data.objects["PropHub_" + lato].rotation_euler.x += radians(20 * verso)
        radice.rotation_euler = [radians(x) for x in f["assetto"]]
        cielo(s, f["sole"], f["quota"])
        if terreno: bpy.data.objects.remove(terreno)
        terreno = suolo(f["quota"])
        cam.location, c.lens = f["cam"], f["focale"]
        cam.rotation_euler = (V(f["mira"]) - V(f["cam"])).to_track_quat('-Z', 'Y').to_euler()
        if not esterno:                                         # un riflesso di luce da dietro la testa, che apre le ombre del cruscotto
            if luce: bpy.data.objects.remove(luce)
            d = bpy.data.lights.new("riflesso", 'AREA')
            d.energy, d.size, d.color = f["riflesso"], .7, (1, .93, .85)
            luce = bpy.data.objects.new("riflesso", d)
            s.collection.objects.link(luce)
            luce.location = V(f["cam"]) + V((-.35, .1, .45))
            luce.rotation_euler = (V(f["mira"]) - luce.location).to_track_quat('-Z', 'Y').to_euler()
        r.resolution_x, r.resolution_y, r.resolution_percentage = f["larga"], f["larga"] * 9 // 16, 40 if bozza else 100
        s.cycles.samples = 32 if bozza else f["campioni"]
        bpy.ops.render.render()
        for file, esposizione in f["file"].items():             # stessa resa, stampata con le sue esposizioni
            s.view_settings.exposure = esposizione
            bpy.data.images["Render Result"].save_render(os.path.join(lavoro, file.replace("/", "__") + ".png"), scene=s)
        print("FOTO", nome, flush=True)


# ================================================================== fuori
def main():
    import argparse, glob, subprocess, tempfile, time
    from PIL import Image
    progetto = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap = argparse.ArgumentParser(description="Fotografie del modello per README e manuale")
    ap.add_argument("--solo", nargs="*", default=list(FOTO), choices=list(FOTO), metavar="NOME", help=" ".join(FOTO))
    ap.add_argument("--bozza", metavar="CARTELLA")
    ap.add_argument("--thread", type=int, default=10)
    ap.add_argument("--gpu", action="store_true")
    ap.add_argument("--blender", default=os.environ.get("BLENDER"))
    a = ap.parse_args()
    exe = a.blender or (sorted(glob.glob(os.path.join(os.environ.get("ProgramFiles", ""), "Blender Foundation", "Blender*", "blender.exe"))) or ["blender"])[-1]
    uscita = a.bozza or os.path.join(progetto, "blender", "renders")
    with tempfile.TemporaryDirectory() as lavoro:
        for modello in ("exterior", "cockpit"):
            nomi = [n for n in a.solo if FOTO[n]["modello"] == modello]
            if not nomi: continue
            t = time.time()
            p = subprocess.run([exe, "-b", "-t", str(a.thread), os.path.join(progetto, "blender", "ov10d_%s.blend" % modello), "--python-exit-code", "1", "--python", os.path.abspath(__file__), "--",
                                progetto, lavoro, str(int(bool(a.bozza))), str(int(a.gpu))] + nomi, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
            print("\n".join(l for l in p.stdout.splitlines() if l.startswith(("FOTO", "Traceback", "  File")) or "Error" in l), "\n%s: %.0f s" % (modello, time.time() - t), flush=True)
            if p.returncode: sys.exit("Blender si e' fermato, codice %d" % p.returncode)
            for f in sorted(glob.glob(os.path.join(lavoro, "*.png"))):
                su = os.path.join(uscita, *os.path.basename(f)[:-4].split("__")) + ".jpg"
                os.makedirs(os.path.dirname(su), exist_ok=True)
                Image.open(f).convert("RGB").save(su, quality=93, optimize=True)            # Pillow non riporta i testi del PNG: niente percorsi
                os.remove(f)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        v = sys.argv[sys.argv.index("--") + 1:]
        in_blender(v[0], v[1], v[2] == "1", v[3] == "1", v[4:])
    else:
        main()
