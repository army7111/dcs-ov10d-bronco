"""Crea le missioni della mod: mod/OV-10D/Missions/QuickStart (Instant Action) e mod/OV-10D/Missions/Single (Mission).
Uso: python -X utf8 tools/make_missions.py        poi: python -X utf8 tools/check_missions.py
Stesso risultato a ogni giro (date fisse negli zip). Tabelle e scrittura Lua vengono da tools/dcs_test/build_mission.py.
Come le trova DCS [MissionEditor/modules/me_quickstart.lua, me_openfile.lua]: serve Missions = {...} in entry.lua; Instant Action legge
Missions/QuickStart/quickstart.lua (elenco e ordine), Mission elenca i .miz di Missions/Single in ordine di titolo. Il titolo e' il campo sortie.
Lingue: l10n/DEFAULT in inglese e l10n/IT in italiano dentro lo stesso .miz [Scripts/dictionary.lua, getMissionDescription].
Posizioni a terra: tutte lette in missioni ufficiali del Caucaso, dove ci sono gia' mezzi o strade. Frequenze: Mods/terrains/Caucasus/Radio.lua."""
import io, math, pathlib, re, sys, zipfile
RAD = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAD / "tools/dcs_test"))
import build_mission as b
from PIL import Image

MOD, IMG = RAD / "mod/OV-10D", RAD / "docs/manuale/img"
FT, KT = b.FT, b.KT
KUTAISI, POSTO, TORRE, DECL = 25, (-284206.9375, 685057.375), 263, 6      # parcheggio 5 (parking_id 55) come missione_completa.py; torre UHF 263.00, canale 13; declinazione circa 6 gradi est
JTAC = 264                                                                # osservatore a terra sulla UHF, l'unica radio gia' provata in DCS: canale 14, accanto alla torre. Le FM (FMHF_REAL) sono ancora da provare
PISTA = (-284889.0, 683854.0)                                             # "From Runway" delle missioni ufficiali, sull'asse; l'asse e' 74 gradi veri [Beacons.lua, airfield25]
MIRA, PRUA = (-285149.0, 682945.0), 74.0                                  # traverso dell'antenna del sentiero di discesa (airfield25_1), portato sull'asse
CAMPO = (*PISTA, 45)
CAMION = [(-289125, 669338), (-289073, 669380), (-289050, 669392), (-288946, 669600), (-288885, 669536)]            # terra battuta usata da mezzi in missioni ufficiali
FILA = [(-288975, 669754), (-288934, 669878)]                             # tratto di strada: due punti "On Road" ufficiali
STRADA = [(-287621, 666509), (-287564, 666398), (-287122, 665661), (-286557, 664037), (-286202, 662828), (-285157, 662417), (-284390, 660973), (-283706, 659841)]      # strada verso ovest, stessi punti
DEPOSITO = [(-285097, 661961), (-285039, 662299), (-284973, 662118), (-284891, 662427)]
BLINDATI, CANNONE, FAC = [(-285373, 662324), (-285171, 662729)], [(-284745, 662383)], (-287460, 663143)
CARICHI = {m[1]: {int(n): c for c, n in re.findall(r'\["CLSID"\] = "([^"]+)", \["num"\] = (\d+)', m[2])}
           for m in re.finditer(r'\["name"\] = "([^"]+)",\s*(?:--[^\n]*\n\s*)?\["pylons"\] = \{(.*?)\n\t\t\t\}', (MOD / "UnitPayloads/OV-10D-Open.lua").read_text(encoding="utf-8").replace("\r", ""), re.S)}


def rotta(da, a):
    """(prua magnetica arrotondata a 5 gradi, miglia nautiche)"""
    dx, dy = a[0] - da[0], a[1] - da[1]
    return f"{int(5 * round((math.degrees(math.atan2(dy, dx)) - DECL) % 360 / 5)) or 360:03d}", f"{math.hypot(dx, dy) / 1852:.0f}"


def gruppo(gid, nome, posti, prua=0.0, via=None, compiti=()):
    """posti = [(tipo, x, y)]; via = altri punti su strada, km/h 29"""
    us = [dict(skill="Average", coldAtStart=False, type=t, unitId=gid * 10 + i, name=f"{nome}-{i + 1}", heading=math.radians(prua) % (2 * math.pi), playerCanDrive=False, x=x, y=y) for i, (t, x, y) in enumerate(posti)]
    x, y = posti[0][1:]
    task = dict(id="ComboTask", params=dict(tasks=[dict(number=i, auto=False, enabled=True, **c) for i, c in enumerate(compiti, 1)]))
    ps = [b.punto(x, y, 32, 8 if via else 0, False, ETA_locked=True, task=task)] + [b.punto(p[0], p[1], 32, 8, False) for p in via or []]
    if via:
        for p in ps: p["action"] = "On Road"
    return dict(visible=False, tasks={}, uncontrollable=False, task="Ground Nothing", groupId=gid, hidden=False, units=us, x=x, y=y, name=nome, start_time=0, route=dict(spans={}, points=ps))


def comando(azione, **k): return dict(id="WrappedAction", params=dict(action=dict(id=azione, params=k)))


# condizioni e azioni: (stringa Lua, voce per l'editor). Forme lette nelle missioni ufficiali, versione 23
def dopo(s): return f"c_time_after({s})", dict(predicate="c_time_after", seconds=s)
def in_zona(z): return f"c_unit_in_zone(1, {z})", dict(predicate="c_unit_in_zone", unit=1, zone=z)
def sotto(m): return f"c_unit_altitude_lower_AGL(1, {m})", dict(predicate="c_unit_altitude_lower_AGL", unit=1, altitude=m)
def sopra(m): return f"c_unit_altitude_higher_AGL(1, {m})", dict(predicate="c_unit_altitude_higher_AGL", unit=1, altitude=m)
def lento(v): return f"c_unit_speed_lower(1, {v})", dict(predicate="c_unit_speed_lower", unit=1, speedU=v)
def distrutto(g): return f"c_group_dead({g})", dict(predicate="c_group_dead", group=g)
def ridotto(g, p): return f"c_group_life_less({g}, {p})", dict(predicate="c_group_life_less", group=g, percent=p)
def segnale(n): return f'c_flag_is_true("{n}")', dict(predicate="c_flag_is_true", flag=str(n))
def alza(n): return f'a_set_flag("{n}");', dict(predicate="a_set_flag", flag=str(n))
def fumo(z): return f'a_effect_smoke({z}, 1, 1, "");', dict(predicate="a_effect_smoke", zone=z, preset=1, density=1, name="")
ATTERRATO = [in_zona(1), sotto(10), lento(1)]                            # m/s [me_utilities.lua, speedUnits: per 3.6 fa km/h]; 1 m/s = 2 nodi, fermo davvero
VINTA = 10


def scrivi(m):
    testi = {"DEFAULT": {}, "IT": {}}
    def chiave(nome, t):
        for k, v in zip(testi, t): testi[k][nome] = v.strip()
        return nome
    def dice(n, t, s): k = chiave(f"DictKey_ActionText_{100 + n}", t); return f'a_out_text_delay(getValueDictByKey("{k}"), {s}, false, 0);', dict(predicate="a_out_text_delay", text=k, KeyDict_text=k, seconds=s, clearview=False, start_delay=0)
    base = b.missione(dict(nome=m["file"], partenza="terra", passi=[], carburante_kg=m["kg"], carichi=CARICHI[m["carico"]] if m.get("carico") else {}, chaff=30, bengala=30, vento=m.get("vento", [2, 70]), ora_s=m["ora"]))
    g = base["coalition"]["blue"]["country"][0]["plane"]["group"][0]; u = g["units"][0]
    x, y, alt = m["da"]; quota = alt * FT if m["via"] == "aria" else 45
    primo = m["rotta"][0]; h = math.radians(m.get("prua", math.degrees(math.atan2(primo[1] - y, primo[0] - x)))) % (2 * math.pi)
    v = m["kt"] * KT * (1 + .02 * quota / 304.8) if m["via"] == "aria" else 0
    p1 = b.punto(x, y, quota, v, ETA_locked=True)
    u.pop("AddPropAircraft", None); u.update(x=x, y=y, alt=quota, speed=v, heading=h, psi=-h, name="Bronco 1", livery_id=m.get("livrea", "USMC mimetica"), Radio=[dict(channels=[251 + i for i in range(20)], modulations={}, channelsNames={})])
    if m["via"] == "pista": p1.update(type="TakeOff", action="From Runway", airdromeId=KUTAISI)
    if m["via"] == "freddo": p1.update(type="TakeOffParking", action="From Parking Area", airdromeId=KUTAISI); u.update(parking="5", parking_id="55")
    punti = [p1] + [b.punto(q[0], q[1], q[2] * FT, 170 * KT, name=q[3]) for q in m["rotta"]]
    if m.get("arrivo"): punti.append(b.punto(*PISTA, 45, 60, type="Land", action="Landing", airdromeId=KUTAISI, name="KUTAISI"))
    g.update(x=x, y=y, name="Bronco", frequency=TORRE, task="AFAC" if m.get("fac") else "CAS", route=dict(points=punti))
    usa = base["coalition"]["blue"]["country"]; usa[:] = usa[:1]
    if m.get("blu"): usa[0]["vehicle"] = dict(group=m["blu"])
    base["coalition"]["red"]["country"] = [dict(id=81, name="CJTF Red", vehicle=dict(group=m["rossi"]))] if m.get("rossi") else []
    base["coalitions"] = dict(neutrals={}, blue=[2, 80], red=[0, 81])
    for l in ("blue", "red"): base["coalition"][l]["bullseye"] = dict(x=PISTA[0], y=PISTA[1])
    zone = [("KUTAISI", *PISTA, 1700)] + m.get("zone", [])
    base["triggers"] = dict(zones=[dict(x=q[1], y=q[2], radius=q[3], zoneId=i, type=0, color={1: 1, 2: 1, 3: 1, 4: .15}, name=q[0], hidden=True, properties={}) for i, q in enumerate(zone, 1)])
    # trigger: l'elenco per l'editor (trigrules) e la forma compilata (trig) dicono la stessa cosa
    regole = [([dopo(2)], [dice(0, m["avvio"], 25)])] + [(c, [dice(i, a, 20) if isinstance(a, tuple) and len(a) == 2 and isinstance(a[1], str) else a for a in az]) for i, (c, az) in enumerate(m["trigger"], 1)]
    n = range(1, len(regole) + 1)
    base["trig"] = dict(actions=["".join(a[0] + " " for a in az) + f"mission.trig.func[{i}]=nil;" for i, (_, az) in zip(n, regole)], events={}, custom={}, func=[f"if mission.trig.conditions[{i}]() then mission.trig.actions[{i}]() end" for i in n],
                        flag=[True for _ in n], conditions=["return(" + " and ".join(q[0] for q in c) + " )" for c, _ in regole], customStartup={}, funcStartup={})
    base["trigrules"] = [dict(rules=[q[1] for q in c], actions=[a[1] for a in az], eventlist="", predicate="triggerOnce", comment=f"{i}") for i, (c, az) in zip(n, regole)]
    if m.get("obiettivo"):
        base["goals"] = [dict(rules=[dict(segnale(VINTA)[1], text="")], side="OFFLINE", score=100, predicate="score", comment="success")]
        base["result"]["offline"] = dict(conditions=[f'return({segnale(VINTA)[0]} )'], actions=["a_set_mission_result(100)"], func=["if mission.result.offline.conditions[1]() then mission.result.offline.actions[1]() end"]); base["result"]["total"] = 1
    pic = "ResKey_ImageBriefing_1"
    base.update(sortie=chiave("DictKey_sortie_1", m["titolo"]), descriptionText=chiave("DictKey_descriptionText_2", m["testo"]), descriptionBlueTask=chiave("DictKey_descriptionBlueTask_3", m["compito"]), descriptionRedTask=chiave("DictKey_descriptionRedTask_4", ("", "")),
                descriptionNeutralsTask=chiave("DictKey_descriptionNeutralsTask_5", ("", "")), pictureFileNameB=[pic], maxDictId=200, currentKey=200, map=dict(centerX=x, centerY=y, zoom=100000), failures={})
    w = base["weather"]; w["name"] = "OV-10D"; w["season"] = dict(temperature=m.get("gradi", 22)); w["clouds"].update(m.get("nubi", {}))
    opz = dict(base["forcedOptions"], labels=0, units="imperial", easyCommunication=False, radio=False)
    base["forcedOptions"] = {}                                             # decidono le opzioni di chi vola
    mag = b.aeroporti(); mag[b.KRYMSK]["coalition"] = "NEUTRAL"; mag[KUTAISI]["coalition"] = "BLUE"
    im = Image.open(IMG / m["foto"]).convert("RGB"); im.thumbnail((960, 720), Image.LANCZOS); jpg = io.BytesIO(); im.save(jpg, "JPEG", quality=82)
    voci = {"mission": "mission = \n" + b.lua(base) + "\n", "options": "options = \n" + b.lua(dict(playerName="", difficulty=opz)) + "\n", "theatre": "Caucasus",
            "warehouses": "warehouses = \n" + b.lua(dict(airports=mag, warehouses={})) + "\n"}
    for k, d in testi.items(): voci[f"l10n/{k}/dictionary"] = "dictionary = \n" + b.lua(d) + "\n"
    voci["l10n/DEFAULT/mapResource"] = "mapResource = \n" + b.lua({pic: "briefing.jpg"}) + "\n"; voci["l10n/IT/mapResource"] = "mapResource = \n{\n}\n"; voci["l10n/DEFAULT/briefing.jpg"] = jpg.getvalue()
    f = MOD / "Missions" / m["cartella"] / (m["file"] + ".miz"); f.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        for k, d in voci.items(): z.writestr(zipfile.ZipInfo(k, (2026, 12, 28, 0, 0, 0)), d, zipfile.ZIP_DEFLATED)
    return f


RADIO = ("RADIO\nKutaisi Tower: UHF 263.00 MHz, channel 13\nKutaisi TACAN: 44X", "RADIO\nTorre di Kutaisi: UHF 263.00 MHz, canale 13\nTACAN di Kutaisi: 44X")
def con_radio(en, it, piu=("", "")): return en.strip() + "\n\n" + RADIO[0] + piu[0], it.strip() + "\n\n" + RADIO[1] + piu[1]

NOTTE, VAL4, USMC = "Desert Storm 1991 - Night, Zuni WP + illumination, 1 AIM-9L, 150 gal, fuel max 71%", "VAL-4 Black Ponies 1969-72 - Zuni HE, 2.75 HE, SUU-11", "USMC - FAC(A), 2.75 WP + HE, 150 gal"
S5, S6 = (-297500, 664000, 2500), (-296500, 663000, 3000)
r5, d5 = rotta(S5, CAMION[2]); r6, d6 = rotta(S6, FILA[0]); IP = (-293440, 659200)
SUD = (-296000, 672000); r7a, d7a = rotta(PISTA, SUD); r7b, d7b = rotta(SUD, IP); r7c, d7c = rotta(IP, DEPOSITO[1]); r7d, d7d = rotta(DEPOSITO[1], PISTA)
finale = 8000.0; hf = math.radians(PRUA)

MISSIONI = [
 dict(cartella="QuickStart", file="OV-10D - Caucasus - Free Flight", titolo=("OV-10D - Free Flight", "OV-10D - Volo libero"), foto="06_apertura.jpg", via="aria", da=(-300000, 660000, 4000), kt=160, kg=600, ora=9 * 3600,
      rotta=[(*PISTA, 4000, "KUTAISI"), (-275900, 695700, 4000, "EAST"), (-281700, 647300, 3000, "SENAKI")], arrivo=True, zone=[("SORVOLO", *PISTA, 4000)],
      testo=con_radio("A clear morning over the plain of western Georgia. You are at 4000 feet, 160 knots, engines running, no weapons on board.\n\nFly the waypoints or go where you like: Kutaisi airfield, the foothills to the east, Senaki to the west. Land at Kutaisi when you have had enough.",
                      "Mattina limpida sulla pianura della Georgia occidentale. Sei a 4000 piedi, 160 nodi, motori accesi, niente armi a bordo.\n\nSegui i punti o vai dove vuoi: l'aeroporto di Kutaisi, le colline a est, Senaki a ovest. Atterra a Kutaisi quando ti basta."),
      compito=("Enjoy the flight.", "Goditi il volo."), avvio=("OV-10D Free Flight. Kutaisi airfield is ahead, TACAN 44X. Tower: UHF 263.00, channel 13.", "OV-10D, volo libero. L'aeroporto di Kutaisi è davanti a te, TACAN 44X. Torre: UHF 263.00, canale 13."),
      trigger=[([in_zona(2)], [("Kutaisi is below you. Next waypoint: the foothills to the east.", "Kutaisi è sotto di te. Prossimo punto: le colline a est.")])]),
 dict(cartella="QuickStart", file="OV-10D - Caucasus - Cold Start", titolo=("OV-10D - Cold Start", "OV-10D - Avviamento a freddo"), foto="03_avviamento.jpg", via="freddo", da=(*POSTO, 0), prua=0, kt=0, kg=600, ora=10 * 3600, arrivo=True,
      rotta=[(-288500, 676500, 3000, "WEST")], obiettivo=True,
      testo=con_radio("Kutaisi, parking 5. The aircraft is cold and dark.\n\nStart both engines with the checklist on the kneeboard (RShift + K) or in the manual, in the Doc folder of the mod. Call the tower, taxi and take off. The mission is complete once you are flying above 500 feet.",
                      "Kutaisi, parcheggio 5. L'aereo è spento.\n\nAvvia i due motori con la checklist della kneeboard (RShift + K) o del manuale, nella cartella Doc della mod. Chiama la torre, rulla e decolla. La missione è riuscita quando voli sopra i 500 piedi."),
      compito=("Start up, taxi and take off from Kutaisi.", "Avvia, rulla e decolla da Kutaisi."), avvio=("OV-10D Cold Start. Checklist on the kneeboard: RShift + K. Tower: UHF 263.00, channel 13.", "OV-10D, avviamento a freddo. Checklist sulla kneeboard: RShift + K. Torre: UHF 263.00, canale 13."),
      trigger=[([dopo(30), sopra(152)], [("Well done: started, taxied and airborne. Mission complete. The rest of the flight is yours.", "Bravo: avviato, rullato e in volo. Missione riuscita. Il resto del volo è tuo."), alza(VINTA)])]),
 dict(cartella="QuickStart", file="OV-10D - Caucasus - Takeoff", titolo=("OV-10D - Takeoff", "OV-10D - Decollo"), foto="05_stacco.jpg", via="pista", da=(*PISTA, 0), prua=PRUA + 180, kt=0, kg=600, ora=10 * 3600, arrivo=True,
      rotta=[(-288500, 676500, 2000, "WEST")], obiettivo=True,
      testo=con_radio("You are lined up on the runway at Kutaisi with both engines running and a light headwind.\n\n1. Flaps down one step (F). Condition levers at T.O./LAND.\n2. Throttles fully forward.\n3. At 80 knots pull gently.\n4. Above 110 knots: gear up (G), flaps up (LShift + F).\n\nThe mission is complete once you are above 1000 feet.",
                      "Sei allineato sulla pista di Kutaisi, motori accesi, poco vento contro.\n\n1. Flap giù di uno scatto (F). Leve di condizione su T.O./LAND.\n2. Manette tutte avanti.\n3. A 80 nodi tira piano.\n4. Sopra i 110 nodi: carrello su (G), flap su (LShift + F).\n\nLa missione è riuscita quando superi i 1000 piedi."),
      compito=("Take off and climb above 1000 feet.", "Decolla e sali sopra i 1000 piedi."), avvio=("OV-10D Takeoff. Flaps one step (F), throttles forward, pull gently at 80 knots.", "OV-10D, decollo. Flap di uno scatto (F), manette avanti, a 80 nodi tira piano."),
      trigger=[([dopo(5), sopra(15)], [("Airborne. Above 110 knots: gear up (G), flaps up (LShift + F).", "In volo. Sopra i 110 nodi: carrello su (G), flap su (LShift + F).")]),
               ([dopo(5), sopra(305)], [("1000 feet. Mission complete.", "1000 piedi. Missione riuscita."), alza(VINTA)])]),
 dict(cartella="QuickStart", file="OV-10D - Caucasus - Landing", titolo=("OV-10D - Landing", "OV-10D - Atterraggio"), foto="05_finale.jpg", via="aria", da=(MIRA[0] - finale * math.cos(hf), MIRA[1] - finale * math.sin(hf), (45 + finale * math.tan(math.radians(3))) / FT), prua=PRUA, kt=120, kg=350, ora=17 * 3600,
      vento=[2, 250], rotta=[(MIRA[0] - 3000 * math.cos(hf), MIRA[1] - 3000 * math.sin(hf), 660, "FINAL")], arrivo=True, obiettivo=True,
      testo=con_radio("You are 4 miles out on final for runway 07 at Kutaisi: 1500 feet, 120 knots, gear and flaps up, a light headwind.\n\n1. Condition levers at T.O./LAND.\n2. Gear down (G), flaps down (F).\n3. Hold about 95 to 100 knots down to the runway.\n4. On the ground hold LAlt + R for reverse, then brake (W).\n\nThe mission is complete when you stop on the airfield.",
                      "Sei a 4 miglia in finale per la pista 07 di Kutaisi: 1500 piedi, 120 nodi, carrello e flap su, poco vento contro.\n\n1. Leve di condizione su T.O./LAND.\n2. Carrello giù (G), flap giù (F).\n3. Tieni circa 95-100 nodi fino alla pista.\n4. A terra tieni premuto LAlt + R per l'inversione, poi frena (W).\n\nLa missione è riuscita quando ti fermi sull'aeroporto."),
      compito=("Land at Kutaisi and stop.", "Atterra a Kutaisi e fermati."), avvio=("OV-10D Landing. Runway 07 is ahead. Gear down (G), flaps down (F), 95 to 100 knots.", "OV-10D, atterraggio. La pista 07 è davanti a te. Carrello giù (G), flap giù (F), 95-100 nodi."),
      trigger=[([dopo(20)] + ATTERRATO, [("Stopped on the airfield. Mission complete.", "Fermo sull'aeroporto. Missione riuscita."), alza(VINTA)])]),
 dict(cartella="QuickStart", file="OV-10D - Caucasus - Ground Attack", titolo=("OV-10D - Ground Attack", "OV-10D - Attacco al suolo"), foto="08_apertura.jpg", via="aria", da=S5, kt=170, kg=450, ora=11 * 3600, carico=VAL4, obiettivo=True, arrivo=True,
      rotta=[(*CAMION[2], 2500, "TARGET")], rossi=[gruppo(20, "Trucks", [(t, *q) for t, q in zip(("Ural-375", "GAZ-66", "Ural-375", "GAZ-66", "UAZ-469"), CAMION)], 40)], zone=[("FUMO", CAMION[3][0] + 120, CAMION[3][1] + 120, 50)],
      testo=con_radio(f"Five unarmed vehicles are parked in the open, course {r5}, {d5} miles from you. A column of smoke rises just beyond them. There are no air defences.\n\nYou carry the load of the Navy Black Ponies: 2.75 inch rockets on stations 1 and 5, SUU-11 minigun pods on stations 2 and 4, Zuni rockets under the wings, plus the four M60 machine guns.\n\nRockets: station switches to FIRE, MSTR ARM ON, press RAlt + Space. Chapter 8 of the manual explains sight and panel.",
                      f"Cinque veicoli disarmati sono fermi allo scoperto, prua {r5}, a {d5} miglia da te. Subito dietro sale una colonna di fumo. Non ci sono difese contraeree.\n\nPorti il carico dei Black Ponies della Marina: razzi da 2,75 pollici sulle stazioni 1 e 5, gondole SUU-11 sulle 2 e 4, razzi Zuni sotto le ali e le quattro mitragliatrici M60.\n\nRazzi: levette delle stazioni su FIRE, MSTR ARM su ON, premi RAlt + Space. Il capitolo 8 del manuale spiega mirino e pannello."),
      compito=("Destroy the five vehicles.", "Distruggi i cinque veicoli."), avvio=(f"OV-10D Ground Attack. Five vehicles by the smoke, course {r5}, {d5} miles. Stations to FIRE, MSTR ARM ON, RAlt + Space.", f"OV-10D, attacco al suolo. Cinque veicoli vicino al fumo, prua {r5}, {d5} miglia. Stazioni su FIRE, MSTR ARM su ON, RAlt + Space."),
      trigger=[([dopo(1)], [fumo(2)]), ([ridotto(20, 60)], [("Good hits. Keep going.", "Bei colpi. Continua così.")]), ([distrutto(20)], [("All vehicles destroyed. Mission complete. Kutaisi is to the east if you want to land.", "Tutti i veicoli distrutti. Missione riuscita. Kutaisi è a est, se vuoi atterrare."), alza(VINTA)])]),
 dict(cartella="QuickStart", file="OV-10D - Caucasus - Night FLIR", titolo=("OV-10D - Night FLIR", "OV-10D - FLIR di notte"), foto="09_apertura.jpg", via="aria", da=S6, kt=150, kg=350, ora=22.5 * 3600, carico=NOTTE, livrea="Grigio uniforme", obiettivo=True, gradi=16, arrivo=True,
      rotta=[(*FILA[0], 3000, "CONVOY 1"), (*STRADA[3], 3000, "CONVOY 2")],
      rossi=[gruppo(20, "Convoy 1", [("Ural-375", FILA[0][0] + (FILA[1][0] - FILA[0][0]) * k / 4, FILA[0][1] + (FILA[1][1] - FILA[0][1]) * k / 4) for k in range(5)], 72),
             gruppo(21, "Convoy 2", [(t, STRADA[0][0] - 12.7 * k, STRADA[0][1] + 24.7 * k) for k, t in enumerate(("UAZ-469", "GAZ-66", "Ural-375", "GAZ-66"))], 297, STRADA[1:])],
      zone=[("CONVOGLIO1", *FILA[0], 3700)],
      testo=con_radio(f"Night, 22:30, clear sky. Two supply convoys are on the roads west of Kutaisi. The first is parked, course {r6}, {d6} miles from you. The second is 2 miles west of it and moving away to the west.\n\nThe cockpit is dark: LCtrl + LAlt + L turns up the panel lights, one step at a time.\n\nThe infrared sensor is already cold and in STBY. Press RCtrl + F until MODE shows CPTR TRK, then slew the turret on to the road. Try both polarities. Chapter 9 of the manual has all the controls.\n\nWeapons: Zuni white phosphorus rockets, 2.75 inch illumination rockets, one AIM-9L. The convoys have no air defences. Destroy the parked convoy with rockets and guns, or just practise tracking.",
                      f"Notte, 22:30, cielo sereno. Due convogli di rifornimenti sono sulle strade a ovest di Kutaisi. Il primo è fermo, prua {r6}, a {d6} miglia da te. Il secondo è 2 miglia più a ovest e si allontana verso ovest.\n\nLa cabina è al buio: LCtrl + LAlt + L alza le luci del cruscotto, un passo alla volta.\n\nIl sensore a infrarossi è già freddo, su STBY. Premi RCtrl + F finché MODE segna CPTR TRK, poi porta la torretta sulla strada. Prova tutte e due le polarità. Il capitolo 9 del manuale ha tutti i comandi.\n\nArmi: razzi Zuni al fosforo bianco, razzi illuminanti da 2,75 pollici, un AIM-9L. I convogli non hanno difese contraeree. Distruggi il convoglio fermo con razzi e mitragliatrici, oppure allenati solo a seguirli."),
      compito=("Find both convoys with the FLIR. Destroy the parked one.", "Trova i due convogli col FLIR. Distruggi quello fermo."), avvio=(f"OV-10D Night FLIR. Panel lights: LCtrl + LAlt + L. The sensor is cold: RCtrl + F until CPTR TRK. Parked convoy: course {r6}, {d6} miles.", f"OV-10D, FLIR di notte. Luci del cruscotto: LCtrl + LAlt + L. Il sensore è freddo: RCtrl + F fino a CPTR TRK. Convoglio fermo: prua {r6}, {d6} miglia."),
      trigger=[([in_zona(2)], [("The parked convoy is within 2 miles. The moving one is on the road to the west.", "Il convoglio fermo è entro 2 miglia. Quello in moto è sulla strada a ovest.")]),
               ([distrutto(20)], [("Parked convoy destroyed. Mission complete. The second one is still moving west.", "Convoglio fermo distrutto. Missione riuscita. Il secondo va ancora verso ovest."), alza(VINTA)])]),
 dict(cartella="Single", file="OV-10D - Caucasus - Forward Air Controller", titolo=("OV-10D - Forward Air Controller", "OV-10D - Controllore aereo avanzato"), foto="01_a_terra.jpg", via="pista", da=(*PISTA, 0), prua=PRUA + 180, kt=0, kg=700, ora=8 * 3600, carico=USMC, fac=True, obiettivo=True, arrivo=True,
      rotta=[(*SUD, 2500, "SOUTH"), (*IP, 2500, "IP"), (*DEPOSITO[1], 2500, "TARGET")], nubi=dict(density=3, base=2500, thickness=300),
      rossi=[gruppo(20, "Supply", [(t, *q) for t, q in zip(("Ural-375", "GAZ-66", "Ural-375", "GAZ-66"), DEPOSITO)], 90), gruppo(21, "Armor", [("BTR-80", *q) for q in BLINDATI], 200), gruppo(22, "Flak", [("ZU-23 Emplacement", *CANNONE[0])], 200)],
      blu=[gruppo(30, "Axeman", [("Hummer", *FAC)], 340, None, [comando("SetInvisible", value=True), comando("SetImmortal", value=True), comando("SetFrequency", frequency=JTAC * 10**6, modulation=0, power=10),
           dict(id="FAC_AttackGroup", params=dict(groupId=20, weaponType=1073741822, designation="WP", datalink=False, frequency=JTAC * 10**6, modulation=0, callname=1, number=1))])],
      zone=[("BERSAGLI", *DEPOSITO[1], 6000)],
      testo=con_radio(f"A small enemy force has set up a supply point beside the road west of Kutaisi: four trucks, two BTR-80s and one ZU-23 anti-aircraft gun. A friendly team, call sign Axeman, watches it from the south.\n\nTake off from Kutaisi and go around by the south.\nSOUTH: course {r7a}, {d7a} miles.\nIP: course {r7b}, {d7b} miles.\nTARGET: course {r7c}, {d7c} miles.\nHOME: course {r7d}, {d7d} miles.\n\nFind the supply point, mark it with white phosphorus rockets on stations 1 and 5, then destroy the trucks with the high explosive rockets on stations 2 and 4 and with the guns. Do not circle within 1.5 miles of the ZU-23 below 5000 feet.\n\nLand back at Kutaisi and stop to complete the mission.",
                      f"Un piccolo reparto nemico ha messo un deposito accanto alla strada a ovest di Kutaisi: quattro camion, due BTR-80 e un cannone contraereo ZU-23. Una squadra amica, nominativo Axeman, lo osserva da sud.\n\nDecolla da Kutaisi e gira da sud.\nSOUTH: prua {r7a}, {d7a} miglia.\nIP: prua {r7b}, {d7b} miglia.\nTARGET: prua {r7c}, {d7c} miglia.\nCASA: prua {r7d}, {d7d} miglia.\n\nTrova il deposito, segnalo coi razzi al fosforo bianco delle stazioni 1 e 5, poi distruggi i camion coi razzi esplosivi delle stazioni 2 e 4 e con le mitragliatrici. Non girare a meno di 1,5 miglia dallo ZU-23 sotto i 5000 piedi.\n\nTorna a Kutaisi, atterra e fermati: solo allora la missione è riuscita.", ("\nAxeman (JTAC): UHF 264.00 MHz, channel 14", "\nAxeman (JTAC): UHF 264.00 MHz, canale 14")),
      compito=("Find and mark the supply point, destroy the trucks, land at Kutaisi.", "Trova e segna il deposito, distruggi i camion, atterra a Kutaisi."), avvio=(f"OV-10D Forward Air Controller. Take off, then course {r7a} to waypoint SOUTH. Tower UHF 263.00 (channel 13), Axeman 264.00 (channel 14).", f"OV-10D, controllore aereo avanzato. Decolla, poi prua {r7a} verso il punto SOUTH. Torre UHF 263.00 (canale 13), Axeman 264.00 (canale 14)."),
      trigger=[([in_zona(2)], [("The supply point is within 3 miles. Axeman is on UHF 264.00, channel 14. Mark it with white phosphorus, watch for the ZU-23.", "Il deposito è entro 3 miglia. Axeman è su UHF 264.00, canale 14. Segnalo col fosforo bianco, attento allo ZU-23.")]),
               ([distrutto(20)], [(f"All four trucks are destroyed. Go home: course {r7d}, {d7d} miles.", f"I quattro camion sono distrutti. Torna a casa: prua {r7d}, {d7d} miglia."), alza(1)]),
               ([segnale(1)] + ATTERRATO, [("Back at Kutaisi. Mission complete.", "Di nuovo a Kutaisi. Missione riuscita."), alza(VINTA)])]),
]


def main():
    fatte = [scrivi(m) for m in MISSIONI]
    for cartella in ("QuickStart", "Single"):                              # un .miz tolto dall'elenco sparisce anche dal disco
        for f in (MOD / "Missions" / cartella).glob("*.miz"):
            if f not in fatte: f.unlink()
    righe = "".join(f"\t{{ file = '{m['file']}.miz' }},\n" for m in MISSIONI if m["cartella"] == "QuickStart")
    (MOD / "Missions/QuickStart/quickstart.lua").write_text("-- Instant Action, in quest'ordine. Generato da tools/make_missions.py: senza name DCS mostra il titolo della missione, nella sua lingua.\nplanes = {\n" + righe + "}\n", encoding="utf-8", newline="\n")
    for f in fatte: print(f.relative_to(RAD).as_posix(), f.stat().st_size // 1024, "KB")


if __name__ == "__main__": main()
