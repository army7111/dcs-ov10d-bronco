-- OV-10D Bronco (open source): trasponditore IFF-SIF AN/APX-64(V), pannello del pilota, EMERGENCY IFF dell'osservatore. NATOPS NAVAIR 01-OV10D-1, 7-12..7-16; 1-46 per l'eiezione.
-- Lo carica navcom.lua. In DCS il trasponditore non esiste fuori dalla cabina: qui si fa la logica del pannello, e chi la vede e' SRS (SRS/autoload.lua, parametri OV10_IFF_*).
--
-- LIMITI
--   * Nessuno interroga davvero: REPLY non si accende mai da sola, e il tono di AUDIO non c'e'. Inventare le interrogazioni sarebbe falso.
--   * La spia IFF segue solo cio' che si puo' sapere: codici azzerati e, col calcolatore guasto, l'apparato colpito; non le risposte mancate.
--   * Eiezione: il sedile del pilota mette in emergenza l'IFF, "overrides all previously selected IFF modes except OFF" [1-46]. NON si fa: DCS non dice all'abitacolo che il pilota e' uscito
--     (ne' sensori, ne' parametri, ne' API del modello di volo) e il tasto, da premere tre volte, dice solo che lo si preme.
--   * LOW vale come NORM (la sensibilita' del ricevitore non esiste), RAD TEST, MON e IFF ANT SEL si muovono e basta.
--   * Azzerati, i codici del modo 4 non si rimettono in missione: la chiave la inserisce il personale a terra [7-15].
local DT = 0.05                  -- passo di navcom.lua
local WARM = 120                 -- s di riscaldamento, 2 minuti [7-16, punto 1]. Lo stesso manuale dice 5 minuti nella nota di pagina 7-14: vale il primo, scritto accanto a STBY
local BLINK = 0.5                -- s senza corrente che non contano: cambio di generatore o invertitore [STIMA]
local SPRING = 3                 -- s: CODE lasciata su HOLD torna su A; un clic vale come tenerla "2 to 3 seconds" [7-15]
local HELD, SETTLE = 2, 15       -- s: tenuta minima su HOLD, e corrente dopo il rilascio perche' i codici restino [7-15]
local IDENT = 30                 -- s di risposta IDENT [7-13]
local TEST_LAG = 1               -- s fra la levetta su TEST e la spia [STIMA]
local OFF, LOW, NORM, EMER = 0, 2, 3, 4                    -- MASTER; 1 e' STBY
local ZERO, B, A, HOLD = 0, 1, 2, 3                        -- CODE
local SRS_RADIO = { [0] = 1, 1, 2, 4, 3 }                  -- ICS_XMIT (INT, UHF, VHF#1, HF, VHF#2) -> numero di radio di SRS, come "selected" in SRS/autoload.lua. INT non e' una radio: vale la UHF

local function P(n) return get_param_handle("OV10_" .. n) end
local p_on, p_status, p_mic, p_caut = P("IFF_ON"), P("IFF_STATUS"), P("IFF_MIC"), P("IFF_CAUT")
local p_m1, p_m2, p_m3, p_m4 = P("IFF_M1"), P("IFF_M2"), P("IFF_M3"), P("IFF_M4")
local l_reply, l_test, dim = P("L_IFF_REPLY"), P("L_IFF_TEST"), P("LT_DIM")

local sw                                                   -- levette di navcom.lua
local warm = 0
local live, dark = false, 0                                -- apparato alimentato; s senza corrente
local codes, latched = true, false                         -- codici del modo 4 presenti; trattenuti da HOLD
local spring, held, settle = 0, 0, nil                     -- s su HOLD, s su HOLD validi, s di corrente dal rilascio
local ident, testing, answers = 0, 0, false

local function master() return math.floor(sw.v.IFF_MASTER * 4 + 0.5) end
local function code() return math.floor(sw.v.IFF_CODE * 3 + 0.5) end
local function digit(v) return math.floor(v * 10 + 0.5) end

function iff_start(dev, switches)
	sw = switches
	for _i, k in ipairs({ "IffMasterNext", "IffMasterPrev", "IffIdentOn", "IffIdentOff", "IffEmer", "IffMode4" }) do dev:listen_command(Keys[k]) end
	if not sw.cold then warm = WARM end                    -- a motori accesi o in volo l'apparato e' gia' caldo
	p_on:set(1)
end

-- EMER e ZERO vogliono la manopola tirata [7-14, 7-15]; la guardia chiusa riporta EMERGENCY IFF su NORMAL, come quelle di AIR START
function iff_changed(id, x)
	if not sw then return end                             -- sw.birth(): i valori di nascita sono gia' buoni
	if id == "IFF_MASTER" and master() == EMER and sw.v.IFF_MASTER_P < 0.5 then sw.key("IFF_MASTER", NORM / 4)
	elseif id == "IFF_CODE" and code() == ZERO and sw.v.IFF_CODE_P < 0.5 then sw.key("IFF_CODE", B / 3)
	elseif (id == "IFF_EMER" or id == "IFF_EMER_G") and sw.v.IFF_EMER_G < 0.5 and sw.v.IFF_EMER ~= 0 then sw.key("IFF_EMER", 0)
	elseif id == "IFF_IDENT" and x > 0.5 and answers then ident = IDENT end
end

function iff_key(command)
	if not sw then return false end                       -- le leve che si mettono a posto alla nascita passano anche di qui
	local m = master()
	if command == Keys.IffMasterNext then sw.key("IFF_MASTER", math.min(m + 1, EMER) / 4)          -- a manopola spinta si ferma su NORM
	elseif command == Keys.IffMasterPrev then sw.key("IFF_MASTER", math.max(m - 1, OFF) / 4)
	elseif command == Keys.IffIdentOn then sw.key("IFF_IDENT", 1)
	elseif command == Keys.IffIdentOff then sw.key("IFF_IDENT", 0)
	elseif command == Keys.IffMode4 then sw.toggle("IFF_M4")
	elseif command == Keys.IffEmer then                    -- tira e gira; ripremuto torna su NORM e spinge
		if m == EMER then sw.key("IFF_MASTER", NORM / 4) sw.key("IFF_MASTER_P", 0)
		else sw.key("IFF_MASTER_P", 1) sw.key("IFF_MASTER", EMER / 4) end
	else return false end
	return true
end

-- codici del modo 4 [7-15, 7-16]. Vanno persi togliendo corrente o con MASTER su OFF, salvo HOLD fatto bene: tenuto, a terra, e poi 15 s di corrente. Vale fino al distacco
local function keep_codes(power)
	local c, ground = code(), on_ground()
	if power then
		live, dark = true, 0
	elseif live then
		dark = dark + DT
		if master() == OFF or dark > BLINK then
			live, settle = false, nil
			if not latched then codes = false end
		end
	end
	if not ground then latched, settle = false, nil end
	if c == HOLD then
		spring = spring + DT
		held = power and ground and held + DT or 0
		settle = held > HELD - DT / 2 and 0 or nil
		if spring > SPRING - DT / 2 then sw.key("IFF_CODE", A / 3) end
	else
		spring, held = 0, 0
		if settle and power then
			settle = settle + DT
			if settle > SETTLE - DT / 2 then latched, settle = true, nil end
		end
	end
	if power and c == ZERO then codes, latched, settle = false, false, nil end
end

function iff_update()
	local m = master()
	local power = m ~= OFF and bus("PRI") and bus("ACP")   -- PRIMARIA in c.c. e in c.a. [FO-2]
	keep_codes(power)
	warm = power and math.min(warm + DT, WARM) or math.max(warm - DT, 0)                           -- si raffredda come si scalda [STIMA]
	local ready = power and warm > WARM - DT / 2 and not broken("IFF")
	local emergency = ready and (m == EMER or sw.v.IFF_EMER > 0.5)                                 -- interruttore dell'osservatore [7-13]; anche da STBY come quello del sedile [1-46]: STIMA
	answers = ready and (m == LOW or m == NORM or emergency)
	ident = answers and math.max(ident - DT, 0) or 0
	if answers and sw.v.IFF_IDENT < -0.5 and ics_mic() == 1 then ident = IDENT end                -- levetta su MIC: IDENT col microfono su XMIT [7-14]
	p_status:set(not answers and 0 or ident > 0 and 2 or 1)

	-- modi: ON risponde. In emergenza "automatic emergency response to all interrogations" [7-13]: anche a levetta su OUT, e il 3/A da' 7700, codice d'emergenza dei controllori
	local function mode(lever, number) return (lever > -0.5 or emergency) and number or -1 end
	p_m1:set(mode(sw.v.IFF_M1, digit(sw.v.IFF_1A) * 10 + digit(sw.v.IFF_1B)))
	p_m2:set(mode(sw.v.IFF_M2, 0))                         -- il codice del modo 2 non si sceglie dal pannello [7-12]: 0 [STIMA]
	p_m3:set(mode(sw.v.IFF_M3, emergency and 7700 or digit(sw.v.IFF_3A) * 1000 + digit(sw.v.IFF_3B) * 100 + digit(sw.v.IFF_3C) * 10 + digit(sw.v.IFF_3D)))
	-- modo 4: morto con MASTER su OFF o STBY, anche se risponde l'emergenza dell'osservatore [7-15]
	local c = code()
	p_m4:set(answers and m >= LOW and sw.v.IFF_M4 > 0.5 and codes and (c == A or c == B) and 1 or 0)
	-- MIC: IDENT col tasto del microfono [7-14]. Quale microfono il manuale non lo dice: la radio scelta con ICS_XMIT [STIMA]
	p_mic:set(answers and sw.v.IFF_IDENT < -0.5 and SRS_RADIO[math.floor(sw.v.ICS_XMIT * 4 + 0.5)] or -1)

	-- spia IFF. Il manuale mette due sole condizioni, corrente e MASTER non su OFF, e fra le cause i codici azzerati e il guasto del calcolatore; "MODE 4 select switch ON" e' una delle cose da
	-- controllare quando la spia e' gia' accesa [7-15]: quindi si accende anche con MODE 4 su OUT
	p_caut:set(power and (not codes or broken("IFF")) and 1 or 0)

	-- prova dei modi: solo con MASTER su NORM [7-16]. Il modo 4 non ha prova. L'apparecchio di prova TS-1843 si da' per montato [STIMA]
	local lever = sw.v.IFF_M1 > 0.5 or sw.v.IFF_M2 > 0.5 or sw.v.IFF_M3 > 0.5 or sw.v.IFF_MC > 0.5
	testing = ready and m == NORM and lever and testing + DT or 0
	local bright = fm_alive() and dim:get() or 1           -- come le altre spie delle console [STIMA]
	l_test:set(power and (testing > TEST_LAG - DT / 2 or sw.v.IFF_TEST_P > 0.5) and bright or 0)
	l_reply:set(power and sw.v.IFF_REPLY_P > 0.5 and sw.v.IFF_AUDIO ~= 0 and bright or 0)          -- premuta si accende solo con AUDIO o LIGHT [7-15]
end
