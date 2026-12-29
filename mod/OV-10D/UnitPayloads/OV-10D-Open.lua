-- OV-10D Bronco (open source): carichi storici per l'editor di missione. Fonti in reference/armamento_storico.md; la divisione esatta fra le stazioni, dove la fonte
-- non la dice, e' una STIMA. "fuel max NN%" nel nome: col carburante interno pieno si passano i 14444 lb [NATOPS 1-64] e un carico pronto non puo' portarsi il carburante;
-- composizioni e percentuali le controlla tools/check_carichi.py. DCS legge da solo questa cartella (me_loadoututils.lua).
-- Spoletta delle Mk 81 e Mk 82: naso M904E4 a 8 s, coda chiusa: si armano solo con BOMB ARM su NOSE & TAIL. Gli 8 s sono quelli dell'OV-10D dei Marines per lo sgancio con richiamata a 2-3 g [TACMAN 4-49, 4-79, 4-80]; la spoletta
-- vera dei Bronco venezuelani e filippini non l'abbiamo trovata [STIMA]. In DCS chi monta la bomba a mano resta sui 4 s di serie, che il TACMAN ammette solo per le frenate [4-49]. Chiavi e valori: quelli dell'attacco di serie, uguali
-- per le due bombe; PRESID e PRESVER come li scrive l'editor quando salva (me_loadoututils.lua) e come stanno nei carichi di serie (F-14BU.lua)
local function fuze()
	return {
		["NFP_PRESID"] = "MDRN_B_A_GPLD", ["NFP_PRESVER"] = 2,
		["NFP_fuze_type_nose"] = "M904E4", ["00_prfx_arm_delay_ctrl_M904E4"] = 8, ["00_prfx_function_delay_ctrl_M904E4"] = 0, ["NFP_VIS_DrawArgNo_56"] = 0,
		["NFP_fuze_type_tail"] = "EMPTY_TAIL", ["NFP_VIS_DrawArgNo_55"] = 0.1,
	}
end
local unitPayloads = {
	["name"] = "OV-10D-Open",
	["payloads"] = {
		-- dstorm.eu, configurazione 10; la L perche' le M andarono ai caccia. La tabella del sito e' vista da davanti, come nelle sue pagine dell'A-10 e dell'F-15E: il missile sta
		-- sotto l'ala sinistra, stazione 6 [deduzione]
		[1] = {
			["name"] = "Desert Storm 1991 - FAC(A), Zuni WP + 2.75 WP, 1 AIM-9L, 150 gal",
			["pylons"] = {
				[1] = { ["CLSID"] = "{OV10_LAU10_WP}", ["num"] = 1 },
				[2] = { ["CLSID"] = "{OV10_TANK_150GAL}", ["num"] = 3 },
				[3] = { ["CLSID"] = "{4F977A2A-CD25-44df-90EF-164BFA2AE72F}", ["num"] = 5 },
				[4] = { ["CLSID"] = "{OV10_AIM9L}", ["num"] = 6 },
			},
			["tasks"] = { [1] = 16, [2] = 31 },
		},
		-- dstorm.eu, configurazione 11: all'inizio due missili
		[2] = {
			["name"] = "Desert Storm 1991 - FAC(A), Zuni WP, 2 AIM-9M, 150 gal, fuel max 69%",
			["pylons"] = {
				[1] = { ["CLSID"] = "{OV10_LAU10_WP}", ["num"] = 1 },
				[2] = { ["CLSID"] = "{OV10_TANK_150GAL}", ["num"] = 3 },
				[3] = { ["CLSID"] = "{OV10_LAU10_WP}", ["num"] = 5 },
				[4] = { ["CLSID"] = "{OV10_AIM9M}", ["num"] = 6 },
				[5] = { ["CLSID"] = "{OV10_AIM9M}", ["num"] = 7 },
			},
			["tasks"] = { [1] = 16, [2] = 17 },
		},
		-- dstorm.eu, configurazione 13; i razzi illuminanti sulla 4 [deduzione, vedi il primo]. La fonte ha il serbatoio da 230 galloni: il 150 e' una scelta nostra, per il peso
		[3] = {
			["name"] = "Desert Storm 1991 - Night, Zuni WP + illumination, 1 AIM-9L, 150 gal, fuel max 71%",
			["pylons"] = {
				[1] = { ["CLSID"] = "{OV10_LAU10_WP}", ["num"] = 1 },
				[2] = { ["CLSID"] = "{OV10_TANK_150GAL}", ["num"] = 3 },
				[3] = { ["CLSID"] = "{647C5F26-BDD1-41e6-A371-8DE1E4CC0E94}", ["num"] = 4 },
				[4] = { ["CLSID"] = "{OV10_LAU10_WP}", ["num"] = 5 },
				[5] = { ["CLSID"] = "{OV10_AIM9L}", ["num"] = 6 },
			},
			["tasks"] = { [1] = 16, [2] = 31 },
		},
		-- dstorm.eu, ov10squadron.com
		[4] = {
			["name"] = "USMC - FAC(A), 2.75 WP + HE, 150 gal",
			["pylons"] = {
				[1] = { ["CLSID"] = "{4F977A2A-CD25-44df-90EF-164BFA2AE72F}", ["num"] = 1 },
				[2] = { ["CLSID"] = "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}", ["num"] = 2 },
				[3] = { ["CLSID"] = "{OV10_TANK_150GAL}", ["num"] = 3 },
				[4] = { ["CLSID"] = "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}", ["num"] = 4 },
				[5] = { ["CLSID"] = "{4F977A2A-CD25-44df-90EF-164BFA2AE72F}", ["num"] = 5 },
			},
			["tasks"] = { [1] = 16, [2] = 31, [3] = 32 },
		},
		-- dstorm.eu; TACMAN A-7
		[5] = {
			["name"] = "USMC - Flares, SUU-25 + WP",
			["pylons"] = {
				[1] = { ["CLSID"] = "{CAE48299-A294-4bad-8EE6-89EFC5DCDF00}", ["num"] = 1 },
				[2] = { ["CLSID"] = "{4F977A2A-CD25-44df-90EF-164BFA2AE72F}", ["num"] = 2 },
				[3] = { ["CLSID"] = "{4F977A2A-CD25-44df-90EF-164BFA2AE72F}", ["num"] = 4 },
				[4] = { ["CLSID"] = "{CAE48299-A294-4bad-8EE6-89EFC5DCDF00}", ["num"] = 5 },
			},
			["tasks"] = { [1] = 16, [2] = 17 },
		},
		-- dstorm.eu: i serbatoi alari solo nei trasferimenti
		[6] = {
			["name"] = "Ferry - 2 x 100 gal + 150 gal, fuel max 94%",
			["pylons"] = {
				[1] = { ["CLSID"] = "{OV10_TANK_150GAL}", ["num"] = 3 },
				[2] = { ["CLSID"] = "{OV10_TANK_100GAL}", ["num"] = 6 },
				[3] = { ["CLSID"] = "{OV10_TANK_100GAL}", ["num"] = 7 },
			},
			["tasks"] = { [1] = 17, [2] = 35 },
		},
		-- blackpony.org; sull'OV-10A la gondola stava anche al centro, sul D li' sparerebbe sulla torretta: due, sulle 2 e 4 [divisione STIMA]
		[7] = {
			["name"] = "VAL-4 Black Ponies 1969-72 - Zuni HE, 2.75 HE, SUU-11",
			["pylons"] = {
				[1] = { ["CLSID"] = "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}", ["num"] = 1 },
				[2] = { ["CLSID"] = "{OV10_SUU11}", ["num"] = 2 },
				[3] = { ["CLSID"] = "{OV10_SUU11}", ["num"] = 4 },
				[4] = { ["CLSID"] = "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}", ["num"] = 5 },
				[5] = { ["CLSID"] = "{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}", ["num"] = 6 },
				[6] = { ["CLSID"] = "{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}", ["num"] = 7 },
			},
			["tasks"] = { [1] = 31, [2] = 32 },
		},
		-- blackpony.org
		[8] = {
			["name"] = "VAL-4 Black Ponies 1969-72 - Zuni HE, 19 x 2.75 HE, SUU-11, fuel max 62%",
			["pylons"] = {
				[1] = { ["CLSID"] = "{FD90A1DC-9147-49FA-BF56-CB83EF0BD32B}", ["num"] = 1 },
				[2] = { ["CLSID"] = "{OV10_SUU11}", ["num"] = 2 },
				[3] = { ["CLSID"] = "{OV10_SUU11}", ["num"] = 4 },
				[4] = { ["CLSID"] = "{FD90A1DC-9147-49FA-BF56-CB83EF0BD32B}", ["num"] = 5 },
				[5] = { ["CLSID"] = "{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}", ["num"] = 6 },
				[6] = { ["CLSID"] = "{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}", ["num"] = 7 },
			},
			["tasks"] = { [1] = 31, [2] = 32 },
		},
		-- blackpony.org; stazioni 1, 3 e 5 [TACMAN A-5]
		[9] = {
			["name"] = "VAL-4 Black Ponies 1971-72 - 3 x CBU-55 FAE, fuel max 85%",
			["pylons"] = {
				[1] = { ["CLSID"] = "{OV10_CBU55}", ["num"] = 1 },
				[2] = { ["CLSID"] = "{OV10_CBU55}", ["num"] = 3 },
				[3] = { ["CLSID"] = "{OV10_CBU55}", ["num"] = 5 },
				[4] = { ["CLSID"] = "{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}", ["num"] = 6 },
				[5] = { ["CLSID"] = "{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}", ["num"] = 7 },
			},
			["tasks"] = { [1] = 31, [2] = 32 },
		},
		-- colpo di stato del 27 novembre 1992
		[10] = {
			["name"] = "Venezuela 1992 - Mk 81, 2.75 HE",
			["pylons"] = {
				[1] = { ["CLSID"] = "{90321C8E-7ED1-47D4-A160-E074D5ABD902}", ["num"] = 1, ["settings"] = fuze() },
				[2] = { ["CLSID"] = "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}", ["num"] = 2 },
				[3] = { ["CLSID"] = "{OV10_TANK_150GAL}", ["num"] = 3 },
				[4] = { ["CLSID"] = "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}", ["num"] = 4 },
				[5] = { ["CLSID"] = "{90321C8E-7ED1-47D4-A160-E074D5ABD902}", ["num"] = 5, ["settings"] = fuze() },
			},
			["tasks"] = { [1] = 31, [2] = 32 },
		},
		-- key.aero, Battle for Marawi
		[11] = {
			["name"] = "Philippines 2017 (Marawi) - 4 x Mk 82, 2.75 HE",
			["pylons"] = {
				[1] = { ["CLSID"] = "{BCE4E030-38E9-423E-98ED-24BE3DA87C32}", ["num"] = 1, ["settings"] = fuze() },
				[2] = { ["CLSID"] = "{BCE4E030-38E9-423E-98ED-24BE3DA87C32}", ["num"] = 2, ["settings"] = fuze() },
				[3] = { ["CLSID"] = "{BCE4E030-38E9-423E-98ED-24BE3DA87C32}", ["num"] = 4, ["settings"] = fuze() },
				[4] = { ["CLSID"] = "{BCE4E030-38E9-423E-98ED-24BE3DA87C32}", ["num"] = 5, ["settings"] = fuze() },
				[5] = { ["CLSID"] = "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}", ["num"] = 6 },
				[6] = { ["CLSID"] = "{A021F29D-18AB-4d3e-985C-FC9C60E35E9E}", ["num"] = 7 },
			},
			["tasks"] = { [1] = 31, [2] = 32 },
		},
		-- OV-10 Bronco Association; sull'OV-10A di China Lake (foto del 29/6/1972) il contenitore sta al centro, sul D il TACMAN lo ammette solo su 2 e 4, con 1, 3 e 5 vuote. Due contenitori: STIMA
		[12] = {
			["name"] = "VMO-2 Vietnam 1970 - 2 x GPU-2/A 20 mm",
			["pylons"] = {
				[1] = { ["CLSID"] = "{OV10_GPU2A}", ["num"] = 2 },
				[2] = { ["CLSID"] = "{OV10_GPU2A}", ["num"] = 4 },
			},
			["tasks"] = { [1] = 31, [2] = 32 },
		},
	},
	["tasks"] = {},
	["unitType"] = "OV-10D-Open",
}
return unitPayloads
