"""Controlla senza avviare DCS le missioni della mod (mod/OV-10D/Missions). Uscita 1 se qualcosa non va.
Il Lua gira nella lua.dll di DCS (tools/dcs_lua.py). Controlla: .miz leggibile, tabelle caricate, trigger compilati ed eseguiti con funzioni finte, funzioni note a
DCS, gruppi zone e chiavi citati che esistono, un solo giocatore, tipi nei file di DCS, carichi ammessi dalla stazione, posizioni nel teatro e quote di volo, immagini, elenco di Instant Action.
Non prova: che DCS mostri le missioni nei menu, che i mezzi seguano la strada, che il bersaglio sia ben visibile. Quello si vede solo in DCS."""
import io, json, pathlib, re, sys, tempfile, zipfile
from PIL import Image
from dcs_lua import run, DCS
from dcs_module import load
RAD = pathlib.Path(__file__).resolve().parents[1]; MIS = RAD / "mod/OV-10D/Missions"
bad = 0
def ok(c, *a):
    global bad
    if not c: bad += 1; print("ERRORE", *a)

d, _ = load()
STAZIONI = {}
for k, v in d.items():
    if m := re.fullmatch(r"aircraft\.Pylons\.(\d+)\.stores\.(\d+)\.CLSID", k): STAZIONI.setdefault(int(float(d[f"aircraft.Pylons.{m[1]}.number"])), set()).add(v)
ok(d.get("done") == "1" and len(STAZIONI) == 7, "entry.lua o stazioni non lette")
ok(re.search(r'Missions\s*=\s*\{\s*\{.*dir\s*=\s*"Missions"', (RAD / "mod/OV-10D/entry.lua").read_text(encoding="utf-8")), "Missions manca in entry.lua")
paesi = (DCS / "Scripts/Database/db_countries.lua").read_text(encoding="utf-8", errors="replace")
torri = (DCS / "Mods/terrains/Caucasus/Radio.lua").read_text(encoding="utf-8", errors="replace")
note = set(re.findall(r'name\s*=\s*"((?:a|c)_\w+)"', "".join((DCS / f"MissionEditor/modules/{f}.lua").read_text(encoding="utf-8", errors="replace") for f in ("me_trigrules", "me_predicates"))))
ok(len(note) > 100, "elenco delle funzioni dei trigger non letto", len(note))

LUA = r'''
local function carica(t, n) local f = assert(loadstring(t, n)); local e = {}; setfenv(f, e); f(); return e[n] end
local function js(v)
	if type(v) == 'table' then local o = {} for k, x in pairs(v) do o[#o + 1] = string.format('%q', tostring(k)):gsub('\\\n', '\\n') .. ':' .. js(x) end return '{' .. table.concat(o, ',') .. '}' end
	if type(v) == 'string' then return '"' .. v:gsub('[%c"\\]', function(c) return string.format('\\u%04x', c:byte()) end) .. '"' end
	return tostring(v)
end
local function leggi(n) local f = io.open(DIR .. n, 'rb'); if not f then return nil end local t = f:read('*a'); f:close(); return t end
local out = { chiamate = {}, errori = {} }
for _, n in ipairs({ 'mission', 'options', 'warehouses' }) do out[n] = carica(leggi(n), n) end
out.DEFAULT, out.IT = carica(leggi('DEFAULT'), 'dictionary'), carica(leggi('IT'), 'dictionary')
out.risorse = carica(leggi('mapResource'), 'mapResource')
-- come il motore: ogni stringa si compila; le funzioni c_ e a_ sono finte e registrano gli argomenti
local m = out.mission
local env = { mission = m, getValueDictByKey = function(k) if not (out.DEFAULT[k] and out.IT[k]) then out.errori[#out.errori + 1] = 'chiave ' .. k end return k end }
setmetatable(env, { __index = function(_, f) return function(...) local a = { f, ... }; for i = 1, #a do a[i] = tostring(a[i]) end out.chiamate[#out.chiamate + 1] = a; return true end end })
local function prova(t, nome)
	for i, s in pairs(t) do if type(s) == 'string' then
		local f, e = loadstring(s); if not f then out.errori[#out.errori + 1] = nome .. ' ' .. i .. ': ' .. e else setfenv(f, env); t[i] = f end
	end end
end
for nome, t in pairs({ trig = m.trig, risultato = m.result.offline }) do
	local copia = t.func; prova(t.conditions, nome); prova(t.actions, nome); prova(copia, nome)
	local n = 0 for i in pairs(t.conditions) do n = n + 1; if not (t.actions[i] and copia[i]) then out.errori[#out.errori + 1] = nome .. ' incompleto ' .. i end end
	for i = 1, n do local good, e = pcall(copia[i]); if not good then out.errori[#out.errori + 1] = nome .. ' ' .. i .. ': ' .. tostring(e) end end
	t.conditions, t.actions, t.func = nil, nil, nil
end
return js(out)
'''
def lista(t): return [t[k] for k in sorted(t, key=lambda k: int(k))] if t else []

def controlla(p):
    n = p.stem
    with zipfile.ZipFile(p) as z, tempfile.TemporaryDirectory() as t:
        ok(z.testzip() is None, n, "zip rovinato"); nomi = z.namelist()
        ok({"mission", "options", "warehouses", "theatre", "l10n/DEFAULT/dictionary", "l10n/DEFAULT/mapResource", "l10n/IT/dictionary"} <= set(nomi), n, "file mancanti", nomi)
        ok(z.read("theatre") == b"Caucasus", n, "teatro")
        for a, q in (("mission",) * 2, ("options",) * 2, ("warehouses",) * 2, ("DEFAULT", "l10n/DEFAULT/dictionary"), ("IT", "l10n/IT/dictionary"), ("mapResource", "l10n/DEFAULT/mapResource")): (pathlib.Path(t) / a).write_bytes(z.read(q))
        r = json.loads(run(f"local DIR = [[{pathlib.Path(t).as_posix()}/]]\n" + LUA))
        risorse = r["risorse"] or {}
        for f in risorse.values(): ok(f"l10n/DEFAULT/{f}" in nomi, n, "risorsa assente", f)
        for k in lista(r["mission"]["pictureFileNameB"]):
            ok(k in risorse, n, "immagine del briefing", k); im = Image.open(io.BytesIO(z.read("l10n/DEFAULT/" + risorse[k]))); im.load(); ok(im.width <= 1024, n, "immagine grande", im.size)
    m, en, it = r["mission"], r["DEFAULT"], r["IT"]
    for e in lista({i: e for i, e in enumerate((r["errori"] or {}).values(), 1)}): ok(False, n, e)
    ok(set(en) == set(it), n, "dizionari diversi")
    for k in ("sortie", "descriptionText", "descriptionBlueTask"): ok(len(en.get(m[k], "")) > 5 and len(it.get(m[k], "")) > 5 and en[m[k]] != it[m[k]], n, "testo", k)
    ok(m["theatre"] == "Caucasus" and not m["requiredModules"], n, "teatro o moduli richiesti")
    gruppi, unita, giocatori = {}, {}, []
    for lato in ("blue", "red", "neutrals"):
        for paese in lista(m["coalition"][lato]["country"]):
            ok(paese["id"] in m["coalitions"][lato].values(), n, "paese fuori dalla coalizione", paese["name"])
            for classe in ("plane", "helicopter", "vehicle", "ship", "static"):
                for g in lista(paese.get(classe, {}).get("group")):
                    ok(g["groupId"] not in gruppi, n, "gruppo doppio", g["groupId"]); gruppi[g["groupId"]] = g
                    for q in lista(g["route"]["points"]) + lista(g["units"]): ok(-450000 < q["x"] < 150000 and 150000 < q["y"] < 950000, n, "fuori dal teatro", g["name"], q["x"], q["y"])
                    for u in lista(g["units"]):
                        ok(u["unitId"] not in unita, n, "unita' doppia", u["unitId"]); unita[u["unitId"]] = u
                        if u["skill"] in ("Player", "Client"): giocatori.append((g, u))
                        else: ok(f'"{u["type"]}"' in paesi, n, "tipo che DCS non ha", u["type"])
    ok(len(giocatori) == 1 and giocatori[0][1]["type"] == d["aircraft.Name"], n, "giocatori", len(giocatori))
    g, u = giocatori[0]; primo = g["route"]["points"]["1"]
    ok(u["skill"] == "Player" and u["unitId"] == 1, n, "unita' del giocatore")
    ok((RAD / "mod/OV-10D/Liveries/OV-10D-Open" / u["livery_id"]).is_dir(), n, "livrea", u["livery_id"])
    for s, q in (u["payload"]["pylons"] or {}).items(): ok(q["CLSID"] in STAZIONI[int(s)], n, "carico non ammesso", s, q["CLSID"])
    ok(100 < u["payload"]["fuel"] <= float(d["aircraft.M_fuel_max"]), n, "carburante")
    ok(primo["type"] in ("Turning Point", "TakeOff", "TakeOffParking") and (primo["type"] == "Turning Point" or primo["airdromeId"] == 25), n, "partenza", primo["type"])
    if primo["type"] == "Turning Point": ok(primo["alt"] > 400 and 55 < primo["speed"] < 110, n, "quota o velocita' di partenza", primo["alt"], primo["speed"])
    ok(r["warehouses"]["airports"]["25"]["coalition"] == "BLUE", n, "Kutaisi non e' blu")
    ok(re.search(rf"airfield25_0.*?\[UHF\] = \{{\w+, {int(g['frequency'])}000000\.", torri, re.S), n, "frequenza della torre", g["frequency"])
    for f, mod in re.findall(r'"frequency": (\d{7,}), (?:"groupId": \d+, )?"modulation": (\d)', json.dumps(m["coalition"], sort_keys=True)):      # JTAC: deve stare sulla UHF AN/ARC-51
        ok(225e6 <= int(f) <= 399.95e6 and mod == "0", n, "JTAC fuori dalla radio UHF", f, mod)
    zone = {z["zoneId"] for z in lista(m["triggers"]["zones"])}
    chiamate = [lista(c) for c in (r["chiamate"] or {}).values()]
    for c in chiamate:
        f, a = c[0], c[1:]; ok(f in note or f == "a_set_mission_result", n, "funzione sconosciuta a DCS", f)
        if f == "c_unit_in_zone": ok(int(a[0]) in unita and int(a[1]) in zone, n, f, a)
        elif f.startswith("c_unit"): ok(int(a[0]) in unita, n, f, a)
        elif f.startswith("c_group"): ok(int(a[0]) in gruppi, n, f, a)
        elif f == "a_effect_smoke": ok(int(a[0]) in zone, n, f, a)
    alzati = {c[1] for c in chiamate if c[0] == "a_set_flag"}; letti = {c[1] for c in chiamate if c[0] == "c_flag_is_true"}
    ok(letti <= alzati, n, "segnale mai alzato", letti - alzati)
    ok(len(lista(m["trigrules"])) == len(m["trig"]["flag"]), n, "trigrules e trig diversi")
    print(f"{n}: {len(gruppi)} gruppi, {len(unita)} unita', {len(lista(m['trigrules']))} trigger, \"{en[m['sortie']]}\" / \"{it[m['sortie']]}\"")
    return en[m["sortie"]]

titoli = [controlla(p) for p in sorted(MIS.rglob("*.miz"))]
ok(len(titoli) >= 6 and len(set(titoli)) == len(titoli), "titoli doppi o poche missioni", len(titoli))
elenco = run(f"local e = {{ _ = function(s) return s end }} local f = assert(loadfile([[{(MIS / 'QuickStart/quickstart.lua').as_posix()}]])) setfenv(f, e) f() local o = {{}} for _, q in ipairs(e.planes) do o[#o + 1] = q.file end return table.concat(o, '|')").split("|")
ok(sorted(elenco) == sorted(p.name for p in (MIS / "QuickStart").glob("*.miz")), "quickstart.lua e cartella diversi", elenco)
print("check_missions:", "tutto a posto" if not bad else f"{bad} errori", f"({len(titoli)} missioni)")
sys.exit(bool(bad))
