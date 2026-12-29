"""Missione per la prova completa fatta da una persona: partenza a freddo a Kutaisi (parcheggio 5), armi, bersagli, elicottero e danni a richiesta dal menu F10.
Uso: python -X utf8 tools/dcs_test/missione_completa.py [--out CARTELLA]     senza --out finisce nelle missioni di Saved Games. La scaletta e' tools/tester/SCHEDA_DI_PROVA.txt.
Posto del parcheggio e frequenze: missione fatta nell'editor e Radio.lua del Caucaso (UHF 263, HF 4.400; TACAN 44X KTS). In FM risponde il JTAC a 40.00, non la torre: in DCS le torri li' sono in AM."""
import argparse, math, pathlib, sys, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_mission as b

KUTAISI, POSTO = 25, (-284206.9375, 685057.375)
CARICHI = {1: "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}", 2: "{90321C8E-7ED1-47D4-A160-E074D5ABD902}", 3: "{OV10_TANK_150GAL}",      # LAU-68 esplosivi, Mk-81, serbatoio da 150 galloni
           4: "{90321C8E-7ED1-47D4-A160-E074D5ABD902}", 5: "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}", 6: "{OV10_AIM9L}", 7: "{OV10_AIM9L}"}
LUA = r'''
-- OV-10D, prova completa. Tutto dal menu radio F10.
local ME = "OV10TEST"
local RANGE = { x = -288500, y = 676500 }        -- circa 5 miglia a ovest-sud-ovest del campo, pianura
local n = 0
local function me() return Unit.getByName(ME) end
local function say(t, s) trigger.action.outText(t, s or 12) end
local function flat(x, y)                        -- il punto di terra piu' vicino, a spirale
	for r = 0, 3000, 150 do for a = 0, 330, 30 do
		local p = { x = x + r * math.cos(math.rad(a)), y = y + r * math.sin(math.rad(a)) }
		if land.getSurfaceType(p) == land.SurfaceType.LAND then return p end
	end end
	return { x = x, y = y }
end
local function ground(name, kind, count, x, y, country)
	local units = {}
	for i = 1, count do units[i] = { type = kind, name = name .. i, x = x + 45 * (i - 1), y = y + 12 * (i % 2), heading = 1.2, skill = "Average", playerCanDrive = false } end
	coalition.addGroup(country or 0, Group.Category.GROUND, { name = name, task = "Ground Nothing", visible = false, units = units, x = x, y = y, route = { points = { { x = x, y = y, type = "Turning Point", action = "Off Road", speed = 0, alt = 0 } } } })
end
local range
local function smoke()
	trigger.action.smoke({ x = range.x + 250, y = land.getHeight(range), z = range.y + 250 }, trigger.smokeColor.Orange)
	say("Fumo arancione 350 m a nord-est dei camion.")
end
local function helo()
	local u = me() if not u then return end
	n = n + 1
	local p, v = u:getPoint(), u:getVelocity()
	local h = math.atan2(v.z, v.x)
	local x, y, alt = p.x + 5000 * math.cos(h), p.z + 5000 * math.sin(h), math.max(p.y, land.getHeight({ x = p.x, y = p.z }) + 600)
	local function wp(d) return { x = x + d * math.cos(h), y = y + d * math.sin(h), alt = alt, alt_type = "BARO", speed = 45, type = "Turning Point", action = "Turning Point",
		task = { id = "ComboTask", params = { tasks = { { number = 1, auto = false, enabled = true, id = "WrappedAction", params = { action = { id = "Option", params = { name = 0, value = 4 } } } } } } } } end
	coalition.addGroup(0, Group.Category.HELICOPTER, { name = "ELI" .. n, task = "Transport", x = x, y = y, route = { points = { wp(0), wp(60000) } },
		units = { { type = "Mi-8MT", name = "ELI" .. n .. "1", x = x, y = y, alt = alt, alt_type = "BARO", speed = 45, heading = h, skill = "Average", payload = { pylons = {}, fuel = 1500, flare = 0, chaff = 0, gun = 0 } } } })
	say("Elicottero ostile, disarmato: 5 km davanti a te, stessa quota, stessa rotta, 90 nodi.")
end
local function hit(side, power)
	return function()
		local u = me() if not u then return end
		local p, q = u:getPosition(), u:getPoint()
		trigger.action.explosion({ x = q.x + p.z.x * side, y = q.y + p.z.y * side - 1.5, z = q.z + p.z.z * side }, power)
		say("Colpo a " .. (side > 0 and "destra" or "sinistra") .. ".", 5)
	end
end
timer.scheduleFunction(function()
	if not (land and land.getSurfaceType) then return env.info("OV10TEST|prova completa|fuori da DCS") end
	range = flat(RANGE.x, RANGE.y)
	ground("CAMION", "Ural-375", 5, range.x, range.y)
	ground("BLINDATO", "BTR-80", 2, range.x + 500, range.y - 250)
	for _, name in ipairs({ "CAMION", "BLINDATO" }) do
		local g = Group.getByName(name)
		if g then g:getController():setOption(AI.Option.Ground.id.ROE, AI.Option.Ground.val.ROE.WEAPON_HOLD) end
	end
	-- osservatore a terra: 40.00 MHz FM, l'unico che in DCS risponde sulle nostre FM (le torri li' trasmettono in AM)
	local post = flat(range.x + 900, range.y + 900)
	ground("JTAC", "Hummer", 1, post.x, post.y, 2)
	local j, target = Group.getByName("JTAC"), Group.getByName("CAMION")
	if j and target then
		local c = j:getController()
		c:setCommand({ id = "SetFrequency", params = { frequency = 40000000, modulation = radio.modulation.FM } })
		c:setCommand({ id = "SetInvisible", params = { value = true } })
		timer.scheduleFunction(function()
			c:pushTask({ id = "FAC_AttackGroup", params = { groupId = target:getID(), weaponType = 1073741822, designation = "WP", datalink = false, frequency = 40000000, modulation = radio.modulation.FM, callname = 1, number = 1 } })
		end, nil, timer.getTime() + 2)
	end
	trigger.action.markToAll(1, "BERSAGLI: 5 camion, 2 blindati, non sparano", { x = range.x, y = 0, z = range.y }, true)
	local m = missionCommands.addSubMenu("Prova OV-10")
	missionCommands.addCommand("Fumo sui bersagli", m, smoke)
	missionCommands.addCommand("Elicottero davanti a me", m, helo)
	missionCommands.addCommand("Danno leggero a sinistra", m, hit(-5, 0.4))
	missionCommands.addCommand("Danno forte a destra", m, hit(4, 2))
	env.info("OV10TEST|prova completa|bersagli " .. string.format("%.0f %.0f", range.x, range.y) .. "|camion " .. tostring(Group.getByName("CAMION") ~= nil) .. "|jtac " .. tostring(Group.getByName("JTAC") ~= nil))
	say("Prova completa OV-10D: Kutaisi, UHF 263.00, HF 4.400, TACAN 44, JTAC 40.00 FM. Menu F10: fumo, elicottero, danni.", 20)
end, nil, timer.getTime() + 2)
'''

def scrivi(out, pista=False):
    """pista=True: stessa missione, ma gia' in pista a motori accesi (per il primo volo di chi prova)"""
    s = dict(nome="PROVA_COMPLETA", partenza="terra", passi=[], carichi=CARICHI, carburante_kg=600, chaff=30, bengala=30, quota_ft=3000, ora_s=9 * 3600, vento=[2, 70])      # DCS vuole la direzione VERSO cui soffia: 70 = da 250, contro per la pista 25 che da' la torre
    m = b.missione(s); w = m["weather"]["wind"]["atGround"]; assert w["speed"] * math.cos(math.radians(w["dir"] + 180 - 250)) > 1.9, "vento in coda sulla pista 25"
    g = m["coalition"]["blue"]["country"][0]["plane"]["group"][0]; u = g["units"][0]; p = g["route"]["points"][0]
    for q in (g, u, p): q.update(x=POSTO[0], y=POSTO[1])
    p.update(type="TakeOffParking", action="From Parking Area", airdromeId=KUTAISI, alt=45); u.update(parking="5", parking_id="55", alt=45, Radio=[dict(channels=[251 + i for i in range(20)], modulations={}, channelsNames={})])
    if pista: p.update(type="TakeOff", action="From Runway"); [u.pop(k) for k in ("parking", "parking_id")]
    g["route"]["points"][1].update(x=-288500, y=676500, alt=914); m["map"].update(centerX=POSTO[0], centerY=POSTO[1])
    m["coalition"]["red"]["country"] = [dict(id=0, name="Russia")]; m.update(sortie="OV-10D primo volo" if pista else "OV-10D prova completa", descriptionText=("Kutaisi, in pista a motori accesi." if pista else "Kutaisi, partenza a freddo.") + " TWR UHF 263.00, HF 4.400. JTAC Axeman 11 su 40.00 FM. TACAN 44X. Bersagli 5 miglia a ovest-sud-ovest. Menu F10: Prova OV-10.")
    import json
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); f = out / ("OV10_PRIMO_VOLO.miz" if pista else "OV10_PROVA_COMPLETA.miz")
    mag = b.aeroporti(); mag[KUTAISI]["coalition"] = "BLUE"
    opz = dict(m["forcedOptions"], labels=0, units="imperial", easyCommunication=False, radio=False)
    m["forcedOptions"] = dict(externalViews=True, optionsView="optview_all")                # il resto lo decidono le opzioni di chi vola
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in {"mission": "mission = \n" + b.lua(m) + "\n", "options": "options = \n" + b.lua(dict(playerName="", difficulty=opz)) + "\n", "theatre": "Caucasus", "warehouses": "warehouses = \n" + b.lua(dict(airports=mag, warehouses={})) + "\n",
                     "l10n/DEFAULT/dictionary": "dictionary = \n{\n}\n", "l10n/DEFAULT/mapResource": 'mapResource = \n{\n\t["ResKey_Action_1"] = "ov10_missione.lua",\n}\n', "l10n/DEFAULT/ov10_missione.lua": LUA}.items(): z.writestr(k, v)
    return f

if __name__ == "__main__":
    case = [p for p in (pathlib.Path.home() / "Saved Games" / n for n in ("DCS", "DCS.openbeta")) if p.is_dir()]          # se ci sono tutte e due, quella usata per ultima
    casa = max(case, key=lambda p: (p / "Logs/dcs.log").stat().st_mtime if (p / "Logs/dcs.log").exists() else 0, default=pathlib.Path.home() / "Saved Games/DCS")
    a = argparse.ArgumentParser(); a.add_argument("--out", default=casa / "Missions"); a.add_argument("--pista", action="store_true", help="in pista a motori accesi"); a = a.parse_args(); print(scrivi(a.out, a.pista))
