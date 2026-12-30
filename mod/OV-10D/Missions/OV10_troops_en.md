# Dropping troops from the OV-10D: instructions for mission makers and servers

Tested in DCS in single player; not yet in multiplayer, nor with CTLD or MOOSE. Any infantry aboard can jump, however it got in; the same group reaches the ground alive: same men, same types, same country, same name. No loadout entry is needed.

## Install

ONCE trigger, TIME MORE 3 condition, DO SCRIPT FILE `OV10_troops.lua` action, after CTLD or MOOSE if present. MIST is not needed. The OV-10D mod must be installed on the server too. Players install nothing else.

The pilot removes the cargo door on the ground, then in flight switches on the green light or uses F10 > Paradrop. Men boarded with the DCS Airborne Troops menu already work this way.

## CTLD and MOOSE

```lua
-- ciribob CTLD, after loading it
table.insert(ctld.aircraftTypeTable, 'OV-10D-Open')
ctld.unitLoadLimits['OV-10D-Open'] = 3
ctld.unitActions['OV-10D-Open'] = { crates = false, troops = true }
table.insert(ctld.loadableGroups, { name = 'Recon (3)', inf = 3, total = 3 })

-- MOOSE Ops.CTLD, before Start; the group name must contain one of the CTLD prefixes
my_ctld.enableFixedWing = true
my_ctld:AddAllowedFixedWingType('OV-10D-Open')
my_ctld:SetUnitCapabilities('OV-10D-Open', false, true, 0, 3, 13, 600)
-- if the instance is a local variable; takeover: its own unload command in flight also comes here
OV10_TROOPS.use(my_ctld, { takeover = true })
```

Dropped teams stay in the CTLD tables: they can be picked up again, and JTACs start. With MOOSE, engineers do not jump, and one cargo always leaves as a whole.
The VEAF CTLD has a paradrop of its own: use that. Pilots rescued with CSAR (ciribob; MOOSE with `OV10_TROOPS.csar = { my_csar }`) stay aboard.

## Your own scripts

Load `OV10_troops.lua` first, then your script. Everything runs on the server only.

```lua
-- 'Bronco 1' is the UNIT name of the aircraft in the editor, not the group and not the player; a Unit object is fine too
-- a group that is alive in the mission: call board() before you remove it
local alpha = Group.getByName('Alpha')
local id = OV10_TROOPS.board('Bronco 1', alpha)
alpha:destroy()                         -- if you forget, the script removes it when they jump

-- or men that exist only in your tables
OV10_TROOPS.board('Bronco 1', { name = 'Alpha', country = country.id.USA, weight = 270, units = {
  { type = 'Soldier M4', name = 'Alpha-1' }, { type = 'Soldier M4', name = 'Alpha-2' }, { type = 'Soldier M249', name = 'Alpha-3' } } })

OV10_TROOPS.unboard('Bronco 1', id)     -- they left some other way: the script just forgets them
OV10_TROOPS.unload('Bronco 1', id)      -- aircraft parked: they get out behind it
OV10_TROOPS.aboard('Bronco 1')          -- list: id, source, name, country, units, jump
OV10_TROOPS.drop('Bronco 1')            -- true, or false and the reason (table below)
OV10_TROOPS.on_landed(function(group, info)      -- info: aircraft, id, source, name, country, coalition, road, men, alive, lost, points; group is nil if nobody is alive
  env.info(info.name .. ': ' .. info.alive .. ' / ' .. info.lost)
end)
```

| Reason | Meaning |
|---|---|
| door | the cargo door is still fitted |
| ground | the aircraft is not flying |
| nobody | nobody aboard who can jump |
| not released | the script that carries them kept them |
| limits | too low or too fast, only with `strict = true` |
| no aircraft | no living aircraft has that unit name |

`weight` in kg: if given, the script writes the weight with setUnitInternalCargo and removes it at the drop; if missing, the weight remains your business. That function writes the total: do not use it together with another script that weighs the same aircraft.

If the server already keeps its own table:

```lua
OV10_TROOPS.provider{ name = 'myserver',
  list = function(unitName, unit) return { { id = 1, name = 'Alpha', country = country.id.USA, units = { { type = 'Soldier M4', name = 'Alpha-1' } } } } end,
  take = function(unitName, load, men) return true end,      -- remove these men and their weight; true if done
  landed = function(group, info) end }
```

## Settings

```lua
OV10_TROOPS.set{ stick = 3, road = 'auto', strict = false, menu = true, flag = 'landed' }      -- after loading the script
```

| Name | Default | Meaning |
|---|---|---|
| stick | 3 | men in one drop |
| road | auto | auto: helper aircraft with DCS canopies, then computed descent for whoever has not come out; virtual: computed descent only |
| run_in | 400 | metres flown by the helper before the point (ESTIMATE) |
| behind, below | 60, 25 | where it starts, metres behind and below (ESTIMATE) |
| near | 35 | metres: no helper aircraft with another aircraft this close. Keep it below `behind` (ESTIMATE) |
| own_types | false | true: everybody descends as his own type; false: whoever is not a Soldier M4 descends as one and becomes himself again on the ground |
| strict | false | true: outside the limits the drop is refused |
| flag | none | flag raised by one for every team on the ground |
| types | OV-10D-Open | aircraft served; for another one: `types = { ['OV-10D-Open'] = { door = 437, signal = 438 }, ['UH-1H'] = {} }` |

## Good to know

- **Names.** The jumpers keep their group and unit names. If a living group or unit already uses one, they take the next free name (`Alpha -2`): DCS would otherwise replace the living one. Always use the `group` and `info.name` you receive.
- **Losses.** Whoever dies in the air or comes down in water is lost, and `info.lost` counts him. Men still aboard when the aircraft is destroyed are lost with it. If it is destroyed after the green light, the men who were already jumping still arrive.
- **More than one stick.** With five men aboard three jump and two stay for the next pass. After landing, those two get out with F10 > Paradrop > `Parked: the men left over get out`: the DCS menu no longer sees them.
- **Helper aircraft.** For about 25 seconds a drop adds an AI group called `OV10 jump 1`, `OV10 jump 2` and so on. Skip that prefix if your script counts aircraft, gives them tasks or keeps score. If another aircraft is within `near` metres of it, it disappears and the computed descent takes over.
- **Two aircraft.** They can drop together. Keep more than 100 m behind the one in front, or its drop will use the computed descent.
- **Without this script** the cockpit lights still come on, but nobody leaves.

## If something goes wrong

Look for `OV10TROOPS|` in dcs.log. `REFUSED` gives the reason; `CARRIER ... FAILED` says the first road dropped nobody and the second one replaced it; `LANDED` closes every team.
