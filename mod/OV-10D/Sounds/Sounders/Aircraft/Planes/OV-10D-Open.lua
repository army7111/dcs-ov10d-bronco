-- OV-10D Bronco (open source): suoni esterni. Plane.lua e' di DCS (plane:new, onUpdate, host); qui solo i due motori.
dofile("Aircraft/Planes/Plane.lua")
dofile("Aircraft/Engines/OV10_T76.lua")

OV10 = plane:new()

function OV10:createEngines()
	for i = 1, 2 do
		self.engines[i] = OV10_T76:new()
		self.engines[i]:init(i, host)
	end
end

OV10:createEngines()

function onUpdate(params)
	OV10:onUpdate(params)
end
