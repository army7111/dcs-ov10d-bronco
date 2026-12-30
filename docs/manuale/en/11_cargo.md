# Cargo bay, troops and doors

![The rear cargo door open](../img/11_apertura.jpg){.apertura}

Behind the observer there is a bay about two and a half metres long. It takes six soldiers or up to 600 kg of boxes.

The cargo door is the tail of the fuselage: it swings sideways in one piece, at the press of a key.

> **AT A GLANCE**
> - Cargo door: `RAlt + C`, only when stopped on the ground. Five seconds.
> - Cockpit doors: `LCtrl + C` closes or opens all four.
> - Loading and unloading troops: radio menu, `Airborne Troops`, with the cargo door open.
> - Five soldiers weigh 450 kg: work out your take-off speed again.
> - Cargo door removed on the ground: `RAlt + RShift + C`. The FLIR stays off.
> - Paradrop: whoever is on board jumps, however they got in, 3 at a time. Cargo door removed, then green light with `RAlt + RShift + J`. The mission needs a script.
> - Dropping crates and supplies is not available.

## The bay

![1, the bay. 2, the cargo door: closed in the side view, open against the left boom in the view from above](../img/11_vano.jpg){.larga}

| Item | Value |
|---|---|
| Usable size, from the real manual | 105 x 30 x 39 in |
| Length in the model | 92 in |
| Maximum load in the mod | 600 kg |
| Soldiers | 6 |
| Weight of one soldier in DCS | 90 kg |

![How much fits](../img/11_capienza_en.svg){.larga}

The real aircraft could carry much more, up to 3200 pounds. The mod’s limit is lower: 600 kg, that is six men at 100 kg, the weight per head the DCS editor uses in its sums. In the game a soldier weighs 90, so six men come to 540 kg.

## Opening and closing the cargo door

```checklist
Cargo door
Aircraft .. STOPPED
Parking brake .. PULLED
Left engine, with troops close by .. OFF
`RAlt + C` .. OPENS
`DOOR OPEN` light .. ON
Troops or cargo .. ON BOARD
`RAlt + C` .. CLOSES
`DOOR OPEN` light .. OUT
```

The door swings 90 degrees to the left in about 5 seconds (estimate). It moves only with the wheels on the ground and the aircraft stopped. If you start rolling while it is moving it stays where it is, and the light reminds you.

![Closed](../img/11_chiuso.jpg)

![Open, on the ground](../img/11_aperto.jpg)

> **WARNING**
> Do not take off with `DOOR OPEN` on. The aircraft shakes and the flaps can be damaged. If you notice it in flight, follow [this procedure](10_emergencies.md#cargo-door-open-in-flight).

## Troops

In the mission editor place the troops near the aircraft and give them the task of embarking. Give your aircraft the `Transport` task.

Then, on the ground close to them:

1. Stop and pull the parking brake.
2. Open the cargo door with `RAlt + C`.
3. Open the radio menu with `RAlt + \`.
4. Choose `Airborne Troops`, then `Embark`, `Embarking` to load or `Disembark`, `Disembark` to unload, and the group.
5. Wait until they have finished.
6. Close the cargo door.

Troops get in and out only with the cargo door open. When they get out, the soldiers line up on the right of the aircraft.

![Five soldiers who have just got out](../img/11_sbarco.jpg)

> **NOTE**
> In DCS we have tested loading and unloading five soldiers with automated commands, always parked on the ground: the weight went up by 449 kg and then returned to what it was. Flying with the soldiers on board, the editor task and the `Airborne Troops` menu worked by hand have yet to be tested. Soldiers on board cannot be seen.

## Dropping paratroopers

> **NOTE**
> The drop has been tested in DCS in single player. It has not been tested in multiplayer yet.

The men are not a store you pick in the hangar. Whoever is on board can jump, wherever they got in: with the DCS `Airborne Troops` menu, with CTLD or with the server’s own script. The same team reaches the ground, alive, with the same men.

The mission needs the `OV10_troops.lua` script: whoever builds the mission adds it. Without it the lights come on but nobody leaves. In flight, `Disembark` in the DCS menu does nothing: we have tested it.

You drop **without the cargo door**: it has to be removed on the ground, before you leave. Opening it in flight is an emergency, not a way to drop.

```checklist
Preparing for the drop, on the ground
Centreline tank .. REMOVED
Aircraft .. STOPPED
Parking brake .. PULLED
`RAlt + RShift + C` .. REMOVES
Door removed message .. READ
Paratroopers .. ON BOARD
Take-off, if the runway is long enough .. FLAPS 0
```

It takes about 15 seconds (estimate): the door first opens, then disappears. The same key puts it back, again only when stopped. You can also do it from the rearming window, with the engines off (with the engines running the ground crew refuses any rearming): right click on station `DOOR`, `PODS`, `OV-10 cargo door removed`. To put it back choose `REMOVE PAYLOAD`. Once refitted it stays open: close it with `RAlt + C`. Mission makers can use the same item in the editor, or the `Cargo Door Removed` box among the aircraft properties.

| In flight without the cargo door | Value |
|---|---|
| Maximum speed | 300 knots |
| Drop speed | 100-110 knots, level |
| Never drop with static line above | 130 knots |
| Minimum height with static line | 700 ft above ground |
| Minimum height in free fall | 1500 ft above ground |

```checklist
Drop, in flight
Height and speed .. WITHIN LIMITS
`RAlt + RCtrl + J` .. AMBER LIGHT
Who is on board .. READ
At the point, wings level .. `RAlt + RShift + J`
Heading, speed and height .. STEADY
Men away message .. READ
```

You need neither `MASTER ARM` nor the stations. The same actions are in the radio menu, `F10`, under `Paradrop`. The green light does not come on when parked or with the cargo door fitted; outside the limits in the table the mod only warns you. It goes off by itself after 15 seconds (estimate).

The men leave about 6 seconds after the green light, some 400 m further on: switch it on just before the point. Fly straight until then. With more than 3 on board, the others stay for the next pass. If you land with them still inside, let them out from `F10`, `Paradrop`, `Parked: the men left over get out`: the DCS menu no longer sees them.

Anyone who comes down in water is lost. Pilots rescued with a CSAR script stay on board: they never jump.

**The FLIR does not work.** Its converter, video tracker and circuit breakers are in the cargo door: without the door the screen shows `FLIR OFF: CARGO DOOR REMOVED`. It works again when you put the door back, but the sensor has to cool down again.

The `DOOR OPEN` light stays on (estimate). Weight, centre of gravity and drag without the door do not change in the mod: we found no data.

> **NOTE**
> The OV-10D of this mod probably did not drop paratroopers. Its manual speaks only of cargo. The procedure comes from the 1992 tactical manual, which covers the OV-10A and OV-10D and has the FLIR cables stowed on the modernised aircraft, usually called D+. Here the drop is a liberty we have taken, and so are the three men at a time: the manual allows four, plus a safety rider.

## For mission makers and servers

The script is in the mod’s `Missions` folder, with a page of instructions: `OV10_troops_en.md`. It works on its own and asks nothing of the players.

1. In the editor create a `ONCE` trigger with the `TIME MORE` condition, 3 seconds.
2. As the action choose `DO SCRIPT FILE` and the file `OV10_troops.lua`.
3. If the mission uses CTLD or MOOSE, load them first.

> **NOTE**
> The server needs the mod too. For the drop the script creates, for a few seconds, an aircraft without a shape, `OV-10D-Jump`: do not place it in the editor. If that fails it computes the descent and the team appears on the ground, with no parachutes in sight.

## Weight and take-off

Five soldiers add about 1000 pounds. In the ground test the centre of gravity hardly moved. Check two things:

- **Weight.** With full fuel and weapons you can go over 14,444 pounds. Take off some fuel or stores.
- **Speed.** Every 1000 pounds raises the take-off speed by 5-8 knots with flaps 20. Use the tables in [chapter 5](05_procedures.md#normal-take-off).

Expect little effect in pitch: if you need to, correct it with the trim.

## The cockpit doors

There are four doors: two for the pilot, two for the observer. Each has its own handle: with the mouse, right-click opens it and left-click closes it. `LCtrl + C` closes them all if at least one is open; otherwise it opens them all.

![The four handles, seen from above. 1 and 2: front left and right. 3 and 4: rear left and right](../img/11_porte_quando.jpg)

| Where you are | Open | Close |
|---|---|---|
| On the ground, below 30 knots | yes | yes |
| On the ground, faster | no | yes |
| In flight, up to 90 knots | no | yes |
| In flight, faster | no | no |

If a door cannot move, the handle springs back by itself.

![All four doors open](../img/11_porte.jpg)

![The front right door seen in DCS](../img/11_porta_dcs.jpg)

After a cold start you find the doors already open. The automatic start closes them once both engines are running. If you start by hand, close them yourself before you taxi.

> **NOTE**
> The `DOOR OPEN` light is for the cargo door only. Check the cockpit doors by eye.

## Sources

- Bay size, cargo door, light: NAVAIR 01-OV10D-1, pages 1-47 and 5-14.
- Carrying troops: NAVAIR 01-60GCB-1, for the OV-10A, page 1-4.
- FLIR in the cargo door: NAVAIR 01-OV10D-1, pages 1-25, 1-27 and 8-7.
- Dropping paratroopers: NWP 55-6-OV10A/D of 1992, pages 10-95 to 10-100.
- Times, door speed limits and capacity: code of mod version 0.3.4. Weight of the soldiers: DCS test and mission editor.
