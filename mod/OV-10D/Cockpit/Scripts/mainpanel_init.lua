-- Pannello principale: collega i parametri scritti dal modello di volo agli argomenti animati di
-- Cockpit_ov10d_open.edm. L'elenco degli argomenti e' generato da blender/scripts/build_cockpit.py
-- (blender/cockpit_args.json). Un argomento mosso da un elemento di clickabledata.lua non ha gauge(): un solo padrone.
shape_name          = "Cockpit_ov10d_open"
livery              = "default"                  -- Liveries/Cockpit_ov10d_open/default: specchi
is_EDM              = true
new_model_format    = true
ambient_light       = { 255, 255, 255 }
ambient_color_day_texture   = { 72, 100, 160 }
ambient_color_night_texture = { 40, 60, 150 }
ambient_color_from_devices  = { 50, 50, 40 }
ambient_color_from_panels   = { 35, 25, 25 }
dusk_border          = 0.4
draw_pilot           = false
use_external_views   = false
day_texture_set_value   = 0.0
night_texture_set_value = 0.1
cockpit_local_point  = { 2.64, 0.29, 0.0 }       -- uguale a Views.lua
external_model_canopy_arg = 38                   -- porte del tettuccio, animate nei due modelli

local controllers = LoRegisterPanelControls()

-- Specchi: un'immagine sola a cavallo dei due vetri (materiale Mirror, u da sinistra a destra). Centro {avanti, alto, destra} rispetto
-- all'occhio e larghezza misurati sul modello; rotazione, distanze di taglio e verso DA PROVARE.
mirrors_data = {
	center_point    = { 0.638, 0.132, 0.0 },
	width           = 0.574,
	aspect          = 6.1,
	rotation        = 0.0,
	animation_speed = 2.0,
	near_clip       = 0.1,
	middle_clip     = 10,
	far_clip        = 60000,
}
mirrors_draw            = CreateGauge()
mirrors_draw.arg_number = 383
mirrors_draw.input      = { 0, 1 }
mirrors_draw.output     = { 1, 0 }
mirrors_draw.controller = controllers.mirrors_draw


local function gauge(arg, param, lo, hi)
	local g = CreateGauge("parameter")
	g.arg_number     = arg
	g.input          = { lo, hi }
	g.output         = { lo, hi }
	g.parameter_name = param
	return g
end

ASI          = gauge(100, "OV10_ASI", 0, 1)            -- 40..400 kt
ALT100       = gauge(101, "OV10_ALT100", 0, 1)         -- lancetta e tamburo delle centinaia: un giro = 1000 ft
ALT1000      = gauge(102, "OV10_ALT1000", 0, 1)        -- tamburo delle migliaia
ALT10K       = gauge(179, "OV10_ALT10K", 0, 1)         -- tamburo delle decine di migliaia
RPM1_L       = gauge(180, "OV10_RPM1_L", 0, 1)         -- contagiri, quadrantino delle unita'
RPM1_R       = gauge(181, "OV10_RPM1_R", 0, 1)
GEAR_IND     = gauge(182, "OV10_GEAR_IND", 0, 1)       -- finestrelle del carrello
VSI          = gauge(103, "OV10_VSI", -1, 1)           -- +-6000 ft/min
ADI_PITCH    = gauge(104, "OV10_ADI_PITCH", -1, 1)
ADI_BANK     = gauge(105, "OV10_ADI_BANK", -1, 1)
HSI          = gauge(106, "OV10_HSI", 0, 1)
RALT         = gauge(107, "OV10_RALT", 0, 1)
TQ_L         = gauge(110, "OV10_TQ_L", 0, 1)
TQ_R         = gauge(111, "OV10_TQ_R", 0, 1)
RPM_L        = gauge(112, "OV10_RPM_L", 0, 1)
RPM_R        = gauge(113, "OV10_RPM_R", 0, 1)
EGT_L        = gauge(114, "OV10_EGT_L", 0, 1)
EGT_R        = gauge(115, "OV10_EGT_R", 0, 1)
OIL_L        = gauge(118, "OV10_OIL_L", 0, 1)
OIL_R        = gauge(119, "OV10_OIL_R", 0, 1)
FUEL         = gauge(120, "OV10_FUEL", 0, 1)
TURN         = gauge(121, "OV10_TURN", -1, 1)
G_METER      = gauge(126, "OV10_G", 0, 1)              -- -4..10 g
AOA          = gauge(129, "OV10_AOA", 0, 1)            -- 0..30 unita'
ELEV_TRIM    = gauge(139, "OV10_TRIM_E", -1, 1)
FLAPS_IND    = gauge(128, "OV10_FLAPS", 0, 1)
STICK_PITCH  = gauge(132, "OV10_STICK_PITCH", -1, 1)
STICK_ROLL   = gauge(133, "OV10_STICK_ROLL", -1, 1)
THROTTLE_L   = gauge(134, "OV10_THROTTLE_L", 0, 1)
THROTTLE_R   = gauge(135, "OV10_THROTTLE_R", 0, 1)
PEDALS       = gauge(138, "OV10_PEDALS", -1, 1)
TRIGGER      = gauge(140, "OV10_TRIGGER", 0, 1)        -- tasti dell'impugnatura
PICKLE       = gauge(141, "OV10_PICKLE", 0, 1)
HAT_PITCH    = gauge(143, "OV10_HAT_PITCH", -1, 1)
HAT_ROLL     = gauge(144, "OV10_HAT_ROLL", -1, 1)
BRAKE_L      = gauge(145, "OV10_BRAKE_L", 0, 1)        -- punta del pedale: freno della ruota sinistra e destra
BRAKE_R      = gauge(146, "OV10_BRAKE_R", 0, 1)
DOOR_FR      = gauge(38, "OV10_DOOR_FR", 0, 1)         -- porte: 0 chiuse, 0.9 aperte, stessi numeri del modello esterno
DOOR_FL      = gauge(87, "OV10_DOOR_FL", 0, 1)
DOOR_RR      = gauge(426, "OV10_DOOR_RR", 0, 1)
DOOR_RL      = gauge(427, "OV10_DOOR_RL", 0, 1)
BREAK_F      = gauge(440, "OV10_BREAK_F", 0, 1)        -- eiezione: vetro del tetto del pilota e dell'osservatore, 0 intero, poi i frammenti; copiati dall'esterno da systems.lua
BREAK_R      = gauge(441, "OV10_BREAK_R", 0, 1)
LASER_FIRE   = gauge(147, "OV10_FLIR_FIRE", 0, 1)      -- pulsante LASER dell'osservatore, scritto da flir.lua

-- spie (fig. 5-1 e 5-2 del NATOPS): logica in fm/src/ov10_lights.h, stesso ordine di cockpit_front.py
L_WHEELS     = gauge(148, "OV10_L_WHEELS", 0, 1)
L_TIT_L      = gauge(149, "OV10_L_TIT_L", 0, 1)
L_TOR_L      = gauge(150, "OV10_L_TOR_L", 0, 1)
L_TIT_R      = gauge(151, "OV10_L_TIT_R", 0, 1)
L_TOR_R      = gauge(152, "OV10_L_TOR_R", 0, 1)
L_FIRE_L     = gauge(153, "OV10_L_FIRE_L", 0, 1)
L_FIRE_R     = gauge(154, "OV10_L_FIRE_R", 0, 1)
L_BOOST      = gauge(155, "OV10_L_BOOST", 0, 1)
L_IGN        = gauge(156, "OV10_L_IGN", 0, 1)
L_FEED       = gauge(157, "OV10_L_FEED", 0, 1)
L_GEN_L      = gauge(158, "OV10_L_GEN_L", 0, 1)
L_GEN_R      = gauge(159, "OV10_L_GEN_R", 0, 1)
L_LOW        = gauge(160, "OV10_L_LOW", 0, 1)
L_CHIP_L     = gauge(161, "OV10_L_CHIP_L", 0, 1)
L_CHIP_R     = gauge(162, "OV10_L_CHIP_R", 0, 1)
L_IFF        = gauge(163, "OV10_L_IFF", 0, 1)
L_INST       = gauge(164, "OV10_L_INST", 0, 1)
L_MTV_L      = gauge(165, "OV10_L_MTV_L", 0, 1)
L_MTV_R      = gauge(166, "OV10_L_MTV_R", 0, 1)
L_AUX_L      = gauge(167, "OV10_L_AUX_L", 0, 1)
L_AUX_C      = gauge(168, "OV10_L_AUX_C", 0, 1)
L_AUX_R      = gauge(169, "OV10_L_AUX_R", 0, 1)
L_DOOR       = gauge(170, "OV10_L_DOOR", 0, 1)
L_GEAR       = gauge(171, "OV10_L_GEAR", 0, 1)
L_HYDP       = gauge(172, "OV10_L_HYDP", 0, 1)
L_PUMP       = gauge(173, "OV10_L_PUMP", 0, 1)
L_TRIM_R     = gauge(174, "OV10_L_TRIM_R", 0, 1)
L_TRIM_A     = gauge(175, "OV10_L_TRIM_A", 0, 1)
L_PLT        = gauge(176, "OV10_L_PLT", 0, 1)
L_LASING     = gauge(177, "OV10_L_LASING", 0, 1)
L_INHIB      = gauge(178, "OV10_L_INHIB", 0, 1)
-- pannelli del sensore: le scrive Systems/flir.lua
L_NOTRDY     = gauge(388, "OV10_L_NOTRDY", 0, 1)   -- NOT READY
L_COOL       = gauge(389, "OV10_L_COOL", 0, 1)     -- COOLING
L_RCVR       = gauge(390, "OV10_L_RCVR", 0, 1)     -- RCVR CONV FAIL
L_OTEMP      = gauge(391, "OV10_L_OTEMP", 0, 1)    -- RCVR O TEMP
L_SERVO      = gauge(392, "OV10_L_SERVO", 0, 1)    -- CONTROL SERVO FAIL
L_PSFAIL     = gauge(393, "OV10_L_PSFAIL", 0, 1)   -- POWER SUPPLY FAIL
L_BIT        = gauge(394, "OV10_L_BIT", 0, 1)      -- BIT ON
L_SYSGO      = gauge(395, "OV10_L_SYSGO", 0, 1)    -- SYS GO
L_LRDF       = gauge(396, "OV10_L_LRDF", 0, 1)     -- LRD FAIL
L_DES        = gauge(397, "OV10_L_DES", 0, 1)      -- DES FAIL
L_LOWP       = gauge(398, "OV10_L_LOWP", 0, 1)     -- LOW POWER
L_CODEF      = gauge(399, "OV10_L_CODEF", 0, 1)    -- CODE FAIL
L_RNGF       = gauge(400, "OV10_L_RNGF", 0, 1)     -- RANGE FAIL
L_TST        = gauge(401, "OV10_L_TST", 0, 1)      -- TST
L_TOFF       = gauge(402, "OV10_L_TOFF", 0, 1)     -- OFF
L_TON        = gauge(403, "OV10_L_TON", 0, 1)      -- ON
L_TGO        = gauge(404, "OV10_L_TGO", 0, 1)      -- GO
L_STAT       = gauge(405, "OV10_L_STAT", 0, 1)     -- STATUS, schermo dell'osservatore
L_STAT_P     = gauge(406, "OV10_L_STAT_P", 0, 1)   -- STATUS, schermo del pilota

-- strumenti, contatori e luci del contratto (07_contratto.md, 3.3). Cifre dei tamburi: valore = cifra / 10
VOLT         = gauge(108, "OV10_VOLT", 0, 1)         -- V/30
AMP          = gauge(109, "OV10_AMP", 0, 1)         -- A/400
OAT          = gauge(116, "OV10_OAT", 0, 1)         -- -70..40 C
G_MAX        = gauge(117, "OV10_GMAX", 0, 1)
G_MIN        = gauge(127, "OV10_GMIN", 0, 1)
BDHI_1       = gauge(122, "OV10_BDHI_1", 0, 1)         -- lancetta ADF
BDHI_2       = gauge(123, "OV10_BDHI_2", 0, 1)         -- lancetta TACAN
CLOCK_H      = gauge(124, "OV10_CLK_H", 0, 1)
CLOCK_M      = gauge(125, "OV10_CLK_M", 0, 1)
BDHI_FLAG    = gauge(131, "OV10_BDHI_FLAG", 0, 1)         -- 1 = distanza valida
NWS          = gauge(142, "OV10_NWS", 0, 1)         -- tasto dello sterzo sull'impugnatura
BARO_D1      = gauge(290, "OV10_BARO_D1", 0, 1)
BARO_D2      = gauge(291, "OV10_BARO_D2", 0, 1)
BARO_D3      = gauge(292, "OV10_BARO_D3", 0, 1)
BARO_D4      = gauge(293, "OV10_BARO_D4", 0, 1)
DME_1        = gauge(301, "OV10_DME_1", 0, 1)
DME_2        = gauge(302, "OV10_DME_2", 0, 1)
DME_3        = gauge(303, "OV10_DME_3", 0, 1)
TCN_D1       = gauge(304, "OV10_TCN_D1", 0, 1)
TCN_D2       = gauge(305, "OV10_TCN_D2", 0, 1)
TCN_D3       = gauge(306, "OV10_TCN_D3", 0, 1)
UHF_D1       = gauge(311, "OV10_UHF_D1", 0, 1)
UHF_D2       = gauge(312, "OV10_UHF_D2", 0, 1)
UHF_D3       = gauge(313, "OV10_UHF_D3", 0, 1)
UHF_D4       = gauge(314, "OV10_UHF_D4", 0, 1)
UHF_D5       = gauge(315, "OV10_UHF_D5", 0, 1)
UHF_CH       = gauge(320, "OV10_UHF_CH", 0, 1)         -- (canale - 1)/19
LT_CONS      = gauge(330, "OV10_LT_CONS", 0, 1)         -- console
LT_INST      = gauge(331, "OV10_LT_INST", 0, 1)         -- strumenti motore e scritte
LT_FLT       = gauge(332, "OV10_LT_FLT", 0, 1)         -- strumenti di volo
LT_FLOOD     = gauge(333, "OV10_LT_FLOOD", 0, 1)         -- riflettori rossi
LT_HIGH      = gauge(334, "OV10_LT_HIGH", 0, 1)         -- luci bianche
LT_RCONS     = gauge(335, "OV10_LT_RCONS", 0, 1)         -- console dietro
LT_RINST     = gauge(336, "OV10_LT_RINST", 0, 1)         -- strumenti dietro
LT_SCOMP     = gauge(382, "OV10_LT_SCOMP", 0, 1)         -- bussola di riserva
L_IDX_SLOW   = gauge(340, "OV10_IDX_SLOW", 0, 1)         -- indicatore d'avvicinamento
L_IDX_ON     = gauge(341, "OV10_IDX_ON", 0, 1)
L_IDX_FAST   = gauge(342, "OV10_IDX_FAST", 0, 1)
RALT_BUG     = gauge(345, "OV10_RALT_BUG", 0, 1)         -- stessa scala del 107
L_RALT       = gauge(381, "OV10_L_RALT", 0, 1)         -- spia LOW
MILS_1       = gauge(351, "OV10_MILS_1", 0, 1)
MILS_2       = gauge(352, "OV10_MILS_2", 0, 1)
MILS_3       = gauge(353, "OV10_MILS_3", 0, 1)
ADI_FLAG     = gauge(378, "OV10_ADI_FLAG", 0, 1)         -- bandierine, 1 = visibile
RALT_FLAG    = gauge(379, "OV10_RALT_FLAG", 0, 1)
AOA_FLAG     = gauge(380, "OV10_AOA_FLAG", 0, 1)
STBY_COMP    = gauge(354, "OV10_STBY_COMP", 0, 1)         -- rosa, 0..360
SLIP         = gauge(384, "OV10_SLIP", -1, 1)          -- palline dello sbandamento, +1 = a destra
COMP_ANN     = gauge(409, "OV10_COMP_ANN", -1, 1)      -- annunciatore della bussola, +1 = indice sul +
CM_D1        = gauge(366, "OV10_CM_D1", 0, 1)
CM_D2        = gauge(367, "OV10_CM_D2", 0, 1)
CM_D3        = gauge(368, "OV10_CM_D3", 0, 1)
CM_D4        = gauge(369, "OV10_CM_D4", 0, 1)
CM_D5        = gauge(370, "OV10_CM_D5", 0, 1)
CM_D6        = gauge(371, "OV10_CM_D6", 0, 1)

-- VHF-FM, HF: cifre dei tamburi e spie TAKE CMD (contratto, Aggiunte RADIO). Le scrive Systems/fm_hf_panel.lua
L_FM_CMD     = gauge(512, "OV10_L_FM_CMD", 0, 1)
L_RFM_CMD    = gauge(513, "OV10_L_RFM_CMD", 0, 1)
FM2_D1       = gauge(521, "OV10_FM2_D1", 0, 1)
FM2_D2       = gauge(522, "OV10_FM2_D2", 0, 1)
FM2_D3       = gauge(523, "OV10_FM2_D3", 0, 1)
FM2_D4       = gauge(524, "OV10_FM2_D4", 0, 1)
FM1_D1       = gauge(525, "OV10_FM1_D1", 0, 1)
FM1_D2       = gauge(526, "OV10_FM1_D2", 0, 1)
FM1_D3       = gauge(527, "OV10_FM1_D3", 0, 1)
FM1_D4       = gauge(528, "OV10_FM1_D4", 0, 1)
RFM1_D1      = gauge(529, "OV10_RFM1_D1", 0, 1)
RFM1_D2      = gauge(530, "OV10_RFM1_D2", 0, 1)
RFM1_D3      = gauge(531, "OV10_RFM1_D3", 0, 1)
RFM1_D4      = gauge(532, "OV10_RFM1_D4", 0, 1)
HF_D1        = gauge(539, "OV10_HF_D1", 0, 1)
HF_D2        = gauge(540, "OV10_HF_D2", 0, 1)
HF_D3        = gauge(541, "OV10_HF_D3", 0, 1)
HF_D4        = gauge(542, "OV10_HF_D4", 0, 1)
HF_D5        = gauge(543, "OV10_HF_D5", 0, 1)

-- IFF: spie da premere (Systems/iff_panel.lua) e bandierina OFF dell'altimetro davanti, 1 = visibile (DLL) [7-15]
L_IFF_REPLY  = gauge(584, "OV10_L_IFF_REPLY", 0, 1)
L_IFF_TEST   = gauge(585, "OV10_L_IFF_TEST", 0, 1)
ALT_FLAG     = gauge(589, "OV10_ALT_FLAG", 0, 1)

args_initial_state = {}
need_to_be_closed = true
