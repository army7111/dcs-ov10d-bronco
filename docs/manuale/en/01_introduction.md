# Introduction

![The OV-10D in a turn](../img/01_apertura.jpg){.apertura}

The OV-10D Bronco flies low and slow, sees in the dark and lands where others cannot. Two turboprops, two seats, and an infrared sensor under the nose.

This mod brings it to DCS World, built from scratch: the 3D model, the cockpit, the flight model and the sounds are all ours.

> **AT A GLANCE**
> - It is a US Marine Corps OV-10D, with a FLIR and a laser rangefinder.
> - You fly from the front seat. You can hop into the back with `2`, but another player cannot join you there.
> - The condition levers are the one new thing to learn: `T.O./LAND` for take-off and landing, `NORMAL FLIGHT` for everything else.
> - Of the 202 cockpit controls, 158 really work, 16 work in part, 16 only with SRS and 12 only move.
> - This is a test release, version 0.3.3. Its known limits are listed here and in chapter 13.

<!-- Do not write the control count by hand: python -X utf8 tools/count_controls.py --scrivi rewrites the line above, the Italian one and the 01_stato figures. -->

> **WARNING**
> For simulation use only. Some of the numbers come from real manuals, but the text describes a mod for a computer game: never use it with a real aircraft.

## The aircraft in brief

The Bronco was made to loiter over troops on the ground. It finds the target, marks it, calls in other aircraft and looks after itself in the meantime.

The D model adds what you need in the dark: a swivelling turret with an infrared camera and a laser, more powerful engines, and exhausts shielded against heat-seeking missiles.

![Parked with the propellers stopped. The turret is the dark ball under the nose](../img/01_a_terra.jpg)

![In flight in DCS](../img/01_in_dcs.jpg)

## What it is made of

| Item | Value |
|---|---|
| Crew | pilot and observer |
| Engines | two T76-G-420/421, 1040 shp each |
| Wing span | 40 ft |
| Length, without the pitot boom | 42 ft 3 in |
| Maximum take-off weight | 14,444 lb |
| Internal fuel | 1622 lb, in five wing tanks |
| Maximum speed, with or without stores | 350 KIAS |
| Fixed guns | four M60Cs, 500 rounds each |
| Store stations | seven: `L`, 1, 2, 3, 4, 5, `R` |

![The main parts, seen from the side, the front and above. The length does not include the pitot boom](../img/01_anatomia.jpg){.larga}

| N. | Part | N. | Part |
|---|---|---|---|
| 1 | AN/AAS-37 turret, with FLIR and laser | 6 | Two T76-Gs of 1040 shp, counter-rotating propellers |
| 2 | Pilot's seat | 7 | Two booms and two fins |
| 3 | Observer's seat | 8 | Wing: two outer pylons and five fuel tanks |
| 4 | Sponsons: four M60Cs and stations 1, 2, 4 and 5 | 9 | Station 3, on the centreline under the fuselage |
| 5 | Cargo bay; its door is the tail cone | 10 | Tailplane between the two fins |

Full performance figures are in [chapter 6](06_flight.md).

## What the mod simulates

![What works, what is simplified, what is missing](../img/01_stato_en.svg){.larga}

The rule is simple: if a switch does something on the real aircraft, it should do it here too. Where we have not managed it, the mouse tooltip usually says `(no function)`. The full list is in [chapter 13](13_appendices.md#known-limits).

The flight model has been checked against published data. Where no data exists we made an estimate, and the manual marks it "(estimate)".

## What the mod does not simulate

- **A second player.** The rear cockpit is complete, but only you can use it, by changing seats.
- **Anyone interrogating your IFF.** The panel works, but DCS has no transponder: only [SRS](07_radio_navigation.md#iff) sees the codes.
- **Voice encryption.** The two `KY 28` panels are drawn only.
- **Laser guidance for bombs.** The laser measures range and nothing else. The reading assumes flat ground.
- **Tracking a vehicle.** The sensor holds a point on the ground, not a moving object.
- **Ice and lack of oxygen.** You can climb without a mask and nothing happens.
- **Circuit breakers.** They are drawn only. The exception is `NO. 3 INV`, which feeds the sensor.
- **Asymmetric flaps and a single landing gear leg that fails.**
- **Seat safety pins and the smoke generator.**

> **NOTE**
> On one engine the mod is kinder than the real aircraft: it climbs better and stays controllable a few knots slower. The comparison is in [chapter 13](13_appendices.md).

## The two seats

Press `1` for the pilot’s seat and `2` for the observer’s. The change is instant.

In the back you have the large FLIR screen, the sensor controls and basic flight instruments. You do not have to go there when flying alone: the pilot can command the turret forward from the front panel.

![The observer’s seat, with the FLIR screen on the left](../img/01_osservatore.jpg)

## Liveries, tasks and loadouts

The mod has two liveries: the three-tone Marine Corps camouflage and a plain grey. You can install others from the `Liveries` page of the updater.

In the mission editor the aircraft accepts five tasks: airborne forward air controller, reconnaissance, close air support, ground attack and transport. The 12 historical loadouts are ready to use; see [chapter 8](08_weapons.md).

![The grey livery](../img/01_livrea_grigia.jpg)

## How to read this manual

- Panel markings are in capitals, as in the cockpit: `CONDITION`, `T.O./LAND`.
- Keys are written as in the game: `RShift + K`.
- Procedures are set in list boxes. In flight the kneeboard holds a 6-page summary of them: open it with `RShift + K`.
- Speeds are in knots indicated, altitudes in feet, weights in pounds, temperatures in degrees Celsius.
- Every abbreviation is explained in the glossary in [chapter 13](13_appendices.md#glossary).

> **TIP**
> First flight? Read [chapter 2](02_installation.md) for the axes, then [automatic start](05_procedures.md#automatic-start) and [normal landing](05_procedures.md#normal-landing). The rest can wait.

## Sources

- Dimensions, weights, engines, maximum speed: NAVAIR 01-OV10D-1, section 1.
- Count of controls: the mod’s code, with `tools/count_controls.py`.
