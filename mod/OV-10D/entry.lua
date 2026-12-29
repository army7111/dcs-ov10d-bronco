-- OV-10D Bronco (open source) - dichiarazione del modulo per DCS World.
-- Scritto da zero per questo progetto. Codice GPL-3.0-or-later, modelli e texture CC-BY-SA-4.0.
-- Provato in DCS 2.9; quello che manca o resta da verificare e' in REALISMO.md.
local self_ID = "OV-10D Bronco (open source)"

-- Immagine del FLIR (OV10_AV.dll, sorgente in avionics/). false: la DLL non si carica e resta la sola simbologia. Va messo a false anche se si
-- cancella il file: con una DLL elencata e mancante DCS non fa pilotare l'aereo [provato].
local FLIR_DLL = true
local binaries = FLIR_DLL and { 'OV10D_FM', 'OV10_AV' } or { 'OV10D_FM' }

declare_plugin(self_ID, {
	installed     = true,
	dirName       = current_mod_path,
	displayName   = _("OV-10D Bronco (open)"),
	fileMenuName  = _("OV-10D (open)"),
	shortName     = "OV-10D",                                                        -- nome in Instant Action, Mission e Training
	version       = "0.3.1",
	state         = "installed",
	developerName = "OV-10D open source project",
	info          = _("North American Rockwell OV-10D Bronco (NOS). Open source: modello, texture e modello di volo scritti da zero."),
	binaries      = binaries,
	InputProfiles = { ["OV-10D-Open"] = current_mod_path .. '/Input/OV-10D' },
	Skins         = { { name = _("OV-10D (open)"), dir = "Skins/1" } },
	encyclopedia_path = current_mod_path .. '/Encyclopedia',
	Missions      = { { name = _("OV-10D (open)"), dir = "Missions" } },     -- Instant Action e Mission: tools/make_missions.py
	LogBook       = { { name = _("OV-10D (open)"), type = "OV-10D-Open" } },
})

mount_vfs_model_path  (current_mod_path .. "/Shapes")
mount_vfs_model_path  (current_mod_path .. "/Cockpit/Shape")
mount_vfs_texture_path(current_mod_path .. "/Textures")
mount_vfs_sound_path  (current_mod_path .. "/Sounds")
mount_vfs_liveries_path(current_mod_path .. "/Liveries")
mount_vfs_texture_path(current_mod_path .. "/Skins/1/ME")   -- finestre dell'interfaccia

dofile(current_mod_path .. "/Views.lua")
make_view_settings('OV-10D-Open', ViewSettings, SnapViews)

dofile(current_mod_path .. "/Suspension.lua")

-- Modello di volo esterno (fm/src). Assi di DCS: x avanti, y in alto, z a destra; origine = origine del modello 3D.
local FM = {
	[1] = self_ID,
	[2] = 'OV10D_FM',
	-- baricentro a vuoto: 26.1% della corda [prove NR70H-570 tab. A4-4, carburante tolto]; quota WP 10.48, 0.045 m sopra l'origine [STIMA].
	-- Il carburante lo aggiunge ed_fm_change_mass alla sua posizione: a serbatoi pieni 27.7%.
	center_of_mass    = { 0.032, 0.045, 0.0 },
	-- {rollio, imbardata, beccheggio, Ixy} in kg*m2. STIMA: scalati dal YOV-10A modificato della NASA TM X-62,320
	-- (16866 / 32865 / 18629 / 2793 a 5253 kg); per l'OV-10A di serie non esistono valori pubblicati.
	moment_of_inertia = { 15500, 30500, 17500, -2000 },
	suspension        = OV10D_suspension,
	disable_built_in_oxygen_system = true,
}

make_flyable('OV-10D-Open', current_mod_path .. '/Cockpit/Scripts/', FM, current_mod_path .. '/comm.lua')

dofile(current_mod_path .. "/Weapons.lua")
dofile(current_mod_path .. "/OV-10D.lua")

plugin_done()
