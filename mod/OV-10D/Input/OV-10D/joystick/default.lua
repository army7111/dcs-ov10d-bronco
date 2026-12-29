-- OV-10D Bronco (open source): comandi da joystick, tutti senza pulsante assegnato. L'elenco e' in ../comandi.lua.
local res = external_profile("Config/Input/Aircrafts/common_joystick_binding.lua")

local ours = external_profile(folder .. "../comandi.lua")
for _i, c in ipairs(ours.keyCommands) do c.combos = nil end   -- le combinazioni sono tasti della tastiera
join(res.keyCommands, ours.keyCommands)
join(res.keyCommands, ours.special)                           -- levette vere a due posizioni: qui e non nella tastiera

join(res.axisCommands, {
	{combos = defaultDeviceAssignmentFor("roll"), action = iCommandPlaneRoll, name = _('Roll')},
	{combos = defaultDeviceAssignmentFor("pitch"), action = iCommandPlanePitch, name = _('Pitch')},
	{combos = defaultDeviceAssignmentFor("rudder"), action = iCommandPlaneRudder, name = _('Rudder')},
	{combos = defaultDeviceAssignmentFor("thrust"), action = iCommandPlaneThrustCommon, name = _('Throttles (both)')},
	{action = iCommandPlaneThrustLeft, name = _('Throttle Left')},
	{action = iCommandPlaneThrustRight, name = _('Throttle Right')},
	-- assi verso il dispositivo SYSTEMS (3), come le manopole ad asse dell'A-10C. Solo fra NORMAL FLIGHT e T.O./LAND: FUEL SHUT-OFF e FEATHER sono
	-- oltre lo scatto e restano sui comandi 'CONDITION lever', cosi' una leva portata a fondo non spegne i motori
	{action = Keys.CondAxis, cockpit_device_id = 3, name = _('Condition Levers (both)')},
	{action = Keys.CondAxisL, cockpit_device_id = 3, name = _('Condition Lever Left')},
	{action = Keys.CondAxisR, cockpit_device_id = 3, name = _('Condition Lever Right')},
	-- verso il dispositivo FLIR (2): velocita' della torretta proporzionale alla corsa
	{action = Keys.FlirSlewAxisH, cockpit_device_id = 2, name = _('Target tracking sight: slew horizontal')},
	{action = Keys.FlirSlewAxisV, cockpit_device_id = 2, name = _('Target tracking sight: slew vertical')},
	{action = iCommandWheelBrake, name = _('Wheel Brakes (both)')},
	{action = iCommandLeftWheelBrake, name = _('Wheel Brake Left')},
	{action = iCommandRightWheelBrake, name = _('Wheel Brake Right')},
})

return res
