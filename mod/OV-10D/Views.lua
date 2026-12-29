-- Punti di vista. CockpitLocalPoint = occhio del pilota anteriore negli assi di DCS (x avanti, y alto, z destra):
-- e' anche l'origine del modello dell'abitacolo (Cockpit_ov10d_open.edm). L'occhio dell'osservatore sta rispetto al suo sedile come quello del
-- pilota: i due sedili del modello distano 1.25 m, quello dietro e' 0.10 m piu' alto. Si passa da un posto all'altro coi tasti 1 e 2.
local function seat(x, y)
	return {
		CockpitLocalPoint      = { x, y, 0.0 },
		CameraViewAngleLimits  = { 20.0, 140.0 },
		CameraAngleRestriction = { false, 90.0, 0.5 },
		CameraAngleLimits      = { 200.0, -80.0, 100.0 },
		EyePoint               = { 0.05, 0.0, 0.0 },
		ShoulderSize           = 0.20,
		Allow360rotation       = false,
		limits_6DOF            = { x = { -0.15, 0.30 }, y = { -0.25, 0.20 }, z = { -0.30, 0.30 }, roll = 90.0 },
	}
end

ViewSettings = {
	Cockpit = { seat(2.64, 0.29), seat(1.39, 0.39) },         -- pilota, osservatore
	Chase  = { LocalPoint = { 2.64, 0.29, 0.0 },  AnglesDefault = { 180.0, -8.0 } },
	Arcade = { LocalPoint = { -18.0, 5.0, 0.0 },  AnglesDefault = { 0.0, -8.0 } },
}

local function snap(h, v, fov)
	return { viewAngle = fov or 85.0, hAngle = h, vAngle = v, x_trans = 0.0, y_trans = 0.0, z_trans = 0.0, rollAngle = 0.0 }
end

local function snaps()
	return {
		[1]  = snap(0, -45),      -- Num 0: strumenti
		[2]  = snap(45, -40),     -- Num 1
		[3]  = snap(0, -70),      -- Num 2
		[4]  = snap(-45, -40),    -- Num 3
		[5]  = snap(90, -10),     -- Num 4
		[6]  = snap(0, -12),      -- Num 5
		[7]  = snap(-90, -10),    -- Num 6
		[8]  = snap(60, 15),      -- Num 7
		[9]  = snap(0, 30),       -- Num 8
		[10] = snap(-60, 15),     -- Num 9
		[11] = snap(0, -12),      -- guardare a ore 12
		[12] = snap(150, 0),      -- guardare dietro a sinistra
		[13] = snap(0, -12),      -- vista predefinita
		[14] = snap(0, -12, 60),  -- vista predefinita in VR
	}
end

SnapViews = { snaps(), snaps() }
