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
> - Dropping paratroopers in flight **does not work yet**: we are working on it.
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

> **WARNING**
> The drop in flight **does not work yet**. We tested it: DCS lets nobody out of the player’s aircraft, and the men stay on board. On the ground, parked, they get out normally. We are preparing our own way to drop any squad. What follows is the real procedure, for when it is there.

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

It takes about 15 seconds (estimate): the door first opens, then disappears. The same key puts it back, again only when stopped. As an alternative, tick `Cargo Door Removed` among the aircraft properties in the mission editor.

| In flight without the cargo door | Value |
|---|---|
| Maximum speed | 300 knots |
| Drop speed | 100-110 knots, level |
| Never drop with static line above | 130 knots |
| Minimum height with static line | 700 ft above ground |
| Minimum height in free fall | 1500 ft above ground |

**The FLIR does not work.** Its converter, video tracker and circuit breakers are in the cargo door: without the door the screen shows `FLIR OFF: CARGO DOOR REMOVED`. It works again when you put the door back, but the sensor has to cool down again.

The `DOOR OPEN` light stays on (estimate). Weight, centre of gravity and drag without the door do not change in the mod: we found no data.

> **NOTE**
> In the mod the drop team is three paratroopers, by choice: the tactical manual gives four plus a safety man.
>
> The OV-10D of this mod probably did not drop paratroopers. Its manual speaks only of cargo. The procedure comes from the 1992 tactical manual, which covers the OV-10A and OV-10D and has the FLIR cables stowed on the modernised aircraft, usually called D+. If the drop comes to the mod, it will be a liberty we take.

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
- Times, door speed limits and capacity: code of mod version 0.3.3. Weight of the soldiers: DCS test and mission editor.
