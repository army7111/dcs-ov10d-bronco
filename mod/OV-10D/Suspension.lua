-- Carrello per il modello di volo esterno. Assi di DCS: x avanti, y in alto, z a destra.
-- Fatti e misure: reference/dcs/00_LEGGIMI.md, sezione Il carrello.
-- Dati reali [NR70H-570]: corsa VERTICALE della ruota col braccio oscillante 16.5 in (0.420 m) davanti e 17.4 in (0.442 m) dietro, lette sul
-- trittico (assi esteso/compresso; l'ammortizzatore ne fa 7.05 e 9.06); raggio di rotolamento 11.09 in (0.282 m) e 12.9 in (0.328 m);
-- sterzo del ruotino 55 gradi per lato. Passo 3.549 m e carreggiata 4.52 m come le quote di NATOPS OV-10D fig. 1-6.
-- Qui e in gear.py la corsa e' quella della ruota: i valori vanno cambiati INSIEME (contratto, 6.12) e provati con fm/test/gear.cpp.
--
-- Legge della molla (DEDOTTA dai commenti di C-130J, F-4E, F-14 e confermata a fine corsa dal nostro registro:
-- 95099 N misurati contro 95102 calcolati):  x = amortizer_basic_length - lunghezza attuale
--     F = amortizer_static_force + spring_force_factor * x ^ rate,  moltiplicata per x / reduce_length se x < reduce_length
-- Quindi con la rampa la forza statica non e' un precarico: a x = 0 la forza e' 0.
-- Equilibrio (banco del carrello, fm/test/gear.cpp), livellato con l'origine a 1.900 m dal suolo:
--     5315 kg (pieno interno): naso 10.6 kN a x = 0.309, principale 20.7 kN a x = 0.317
--     6552 kg (massimo):       naso a x = 0.325, principale a x = 0.346
-- Atterraggio a 14444 lb e 13.4 ft/s: 49 kN e 0.317 m per gamba; a 16.7 ft/s (limite di rottura) 65.5 kN e 0.427 m, dentro la corsa.
-- STIMATI (nessuna fonte per l'OV-10): schiacciamento statico (+-0.06 m, dalle fotografie), rigidezze, esponenti, smorzamenti, attriti, masse,
-- momenti frenanti. Lo smorzamento di ritorno e' il minore che non fa saltellare in nessuna prova; i moduli ED vanno da 4e3 a 1.25e5.
-- Il criterio con cui DCS dichiara rotta una gamba non e' documentato (reference/dcs/02, par. 5).
local function wheel(t)
	local w = {
		mass                                 = t.mass,
		moment_of_inertia                    = { t.mass * 0.2, t.mass * 0.05, t.mass * 0.2 },
		damage_element                       = t.damage_element,
		collision_shell_name                 = t.shell,       -- come A-4E-C, C-130J, AV-8B, F-4E, F-14
		self_attitude                        = (t.trail or 0) > 0,      -- solo il ruotino: libero quando la DLL da' SELF_ATTITUDE = 1, come A-4E-C e C-101
		yaw_limit                            = t.yaw_limit or 0.0,
		damper_coeff                         = t.damper_coeff or 0.0,
		allowable_hard_contact_length        = 0.5,           -- maggiore della corsa, come F-4E/F-14 (naso) e C-130J
		wheel_axle_offset                    = t.trail or 0.0,       -- avancorsa: con 0 DCS non lascia orientare la ruota, che in frenata fa girare l'aereo su se stesso
		amortizer_min_length                 = 0.0,
		amortizer_max_length                 = t.stroke,
		amortizer_basic_length               = t.stroke,
		amortizer_reduce_length              = t.reduce,
		amortizer_spring_force_factor        = t.spring,
		amortizer_spring_force_factor_rate   = t.rate,
		amortizer_static_force               = t.preload,
		amortizer_direct_damper_force_factor = t.damper,
		amortizer_back_damper_force_factor   = t.back,
		wheel_radius                         = t.radius,
		wheel_static_friction_factor         = 0.65,          -- STIMA, come il laterale
		wheel_side_friction_factor           = 0.65,
		wheel_roll_friction_factor           = 0.025,
		wheel_glide_friction_factor          = 0.30,
		wheel_damage_force_factor            = 250.0,       -- come A-4E-C e C-101
		wheel_damage_speed                   = 180.0,
		wheel_moment_of_inertia              = t.wheel_inertia,
		wheel_brake_moment_max               = t.brake or 0.0,
		wheel_kz_factor                      = 0.30,
		noise_k                              = 0.4,
		anti_skid_installed                  = false,
		arg_post                             = t.arg_post,
		arg_amortizer                        = t.arg_amortizer,       -- 0 esteso, 1 corsa intera; gear.py
		arg_wheel_rotation                   = t.arg_rotation,
		arg_wheel_damage                     = t.arg_damage,          -- gomma a terra (tabella Damage, damage.py): 134 naso, 136 sinistra, 135 destra, come C-101, F-5E, AV-8B
		arg_wheel_yaw                        = t.arg_yaw or -1,       -- solo il ruotino (NoseSteer in gear.py): DCS scrive negativo quando si gira a destra
	}
	return w
end

-- damage_element = cella di danno della ruota: 83 WHEEL_F, 84 WHEEL_L, 85 WHEEL_R (Damage.lua:478-486), come in 10
-- moduli ufficiali su 13 e nell'A-4E-C. Le tre celle esistono nella tabella Damage di OV-10D.lua e come gusci
-- nel modello di collisione (blender/scripts/make_collision.py), insieme alla linea di collisione di ogni gamba.
-- La posizione delle gambe sta in OV-10D.lua (nose_gear_pos, main_gear_pos): qui non si ripete.
OV10D_suspension = {
	wheel{ -- anteriore
		mass = 29.7, stroke = 0.420, radius = 0.282, trail = 0.34,      -- asse 0.34 m dietro la gamba a terra: biscottino e forcella di NR70H-570 [blender/scripts/gear.py, nose_gear]
		spring = 2.83e7, rate = 7.0, preload = 3000, reduce = 0.02, damper = 1.0e4, back = 2.4e4, wheel_inertia = 0.933, arg_yaw = 2,
		yaw_limit = math.rad(55), damper_coeff = 300.0, damage_element = 83, arg_damage = 134, arg_post = 0, arg_amortizer = 1, arg_rotation = 101, shell = "WHEEL_F",
	},
	wheel{ -- principale sinistro
		mass = 42.9, stroke = 0.442, radius = 0.328,
		spring = 2.41e6, rate = 4.8, preload = 11000, reduce = 0.02, damper = 1.1e4, back = 3.6e4, wheel_inertia = 1.20, brake = 4500,
		damage_element = 84, arg_damage = 136, arg_post = 5, arg_amortizer = 6, arg_rotation = 102, shell = "WHEEL_L",
	},
	wheel{ -- principale destro
		mass = 42.9, stroke = 0.442, radius = 0.328,
		spring = 2.41e6, rate = 4.8, preload = 11000, reduce = 0.02, damper = 1.1e4, back = 3.6e4, wheel_inertia = 1.20, brake = 4500,
		damage_element = 85, arg_damage = 135, arg_post = 3, arg_amortizer = 4, arg_rotation = 103, shell = "WHEEL_R",
	},
}
