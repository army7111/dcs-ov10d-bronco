# Flight and performance

![Slow, steady, and it turns in very little space](../img/06_apertura.jpg){.larga}

What the aircraft can do, at what speeds, and what happens if you overdo it. The numbers come from the mod’s flight model. Next to them, where one exists, is the figure for the real aircraft.

> **AT A GLANCE**
> - Climb: **130 knots**. Cruise at 10,000 feet: **160**. Top level speed: **259**, clean at 10,000 lb, at sea level.
> - Gear and flaps 20 below **158** knots, flaps 40 below **130**. Never above **350**.
> - Weight matters: from 10,000 to 14,000 lb the stall goes up by 15 knots.
> - On one engine: **110 knots at least** (130 at 14,000 lb), flaps up. If you do not climb, jettison the stores.
> - Up to **+4.5 g** in a straight pull, **3.6 g** if you roll at the same time. Above 13,000 lb the first limit drops: 4.2 g at 14,000.

## Speeds

![Usable range in each configuration, at 12,000 lb](../img/06_velocita_en.svg){.larga}

### Your speeds by weight

Knots indicated. Use the row for your weight, or the next heavier one if you are in between.

| Weight, lb | Take-off, flaps 20 | Short take-off, flaps 20 | Final, flaps 20 | Short final, flaps 40 | One engine, minimum |
|---|---:|---:|---:|---:|---:|
| 10,000 | 80 | 76 | 87 | 74 | 110 |
| 11,000 | 85 | 82 | 94 | 78 | 115 |
| 12,000 | 91 | 88 | 101 | 82 | 120 |
| 13,000 | 98 | 94 | 108 | 86 | 125 |
| 14,000 | 106 | 100 | 115 | 89 | 130 |

> **NOTE**
> Above 13,000 lb the real aircraft is not meant to land: the 14,000 row is for when you must come straight back.

### The limits

| Limit | Value | If you exceed it, in the mod |
|---|---|---|
| Maximum speed | 350 KIAS, 315 at 20,000 ft | It shakes. From 15% over, wing and tail wear out; from 25%, a piece comes off (see below) |
| Gear | 158 KIAS | Shaking. No damage |
| Flaps 20 | 158 KIAS | Shaking. Near 193 an outer flap comes off (estimate) |
| Flaps 40 | 130 KIAS | Shaking. Near 159 an outer flap comes off (estimate) |
| Crosswind | 20 knots | Less and less pedal is left |
| Take-off weight | 14,444 lb | Long run, poor climb |
| Landing weight | 13,000 lb | – |
| Sink rate at touchdown | 600 ft/min | Beyond 1200, wheels and fuselage get damaged; sooner if you land crooked (estimate) |
| Zero or negative g | 10 s | Oil pressure drops, the propeller moves towards feather, then the engine stops (times estimated) |
| Tank jettison | 150 KIAS, level | – |

### If you go too fast

- **Beyond 350 knots** the aircraft shakes, more and more. The limit drops with height: 315 at 20,000 feet.
- **Beyond 402** the outer wings and the tail wear out. At height it happens sooner: what counts is 15% over the limit.
- **Beyond 437** a piece comes off in about 4 seconds.
- **With a flap missing** the aircraft rolls to that side. Slow down gently and hold it level with the stick.

> **NOTE**
> Real limits, estimated damage thresholds. Everything is repaired on the ground; with DCS invulnerability nothing happens. In DCS the autopilot used for testing (the mod does not have one) lost an outer flap at 195 knots with flaps 20 and at 161 with flaps 40, and in a dive the outer wings and the elevator. Repair and invulnerability, for this damage, have not been tested in DCS yet.

## Stall

![Stall speed against weight, flaps and power](../img/06_stallo_en.svg){.larga}

Propeller wash blows over the wing. With power on, the stall speed drops a lot: at 10,000 lb with flaps 40, from 68 to 48 knots. That is the secret of short strips, and a trap: cut the power and that lift is gone.

| Weight, lb | Clean | Flaps 20, gear down | Flaps 40, gear down |
|---|---:|---:|---:|
| 8,000 | 75 | 67 | 60 |
| 10,000 | 84 | 77 | 68 |
| 12,000 | 92 | 90 | 79 |
| 14,000 | 99 | 97 | 91 |

Knots indicated, engines at idle, measured in the mod. The figures of the real manual are in [chapter 10](10_emergencies.md#stall-and-spin).

### How to recognise it and get out

- **Before:** the pedals shake about 4 knots above the stall.
- **During:** the nose drops. At idle the wings stay almost level.
- **Get out:** stick forward, power up, wings level. On the bench, at 10,000 lb, this costs about 85 feet clean and about 100 with flaps 40.

> **WARNING**
> Holding the stick back with power and flaps 40 rolls the aircraft over. Let go, and on the bench it recovers within 3.5 seconds.

### The stall in a turn

![More g needs more speed to keep flying](../img/06_stallo_virata_en.svg){.larga}

At 60 degrees of bank you are at 2 g: at 10,000 lb clean, the stall goes from 84 to 117 knots.

### Spin

1. Power to idle.
2. Full pedal against the rotation.
3. Stick slightly forward, ailerons neutral.
4. Gear and flaps up.
5. When it stops: pedals centred and pull out gently.

> **WARNING**
> If you leave the flaps down, the recovery dive takes you past their limit speed. At 11,500 lb or more an outer flap comes off, above all at 40; at 10,000 lb you get close.

On the bench one turn costs about 460 feet and the aircraft stops turning in less than one turn. Getting back to level flight takes, from the start of the recovery, 1,500 to 1,750 feet after three turns and 3,050 to 3,200 after six or more: the real manual says about 2,500, without saying after how many turns. With one engine at full power it comes out later.

In DCS the test autopilot flew an upright spin of six turns and an inverted one of three: it comes out in less than one turn. To get back to level flight, pulling 2.5 g, it used about 3,400 feet from the first and 3,700 from the second. Keep a margin.

## How many g

![The g envelope, and what lies beyond](../img/06_inviluppo_g_en.svg){.larga}

| Weight, lb | Limit | Beyond, the wing may bend | Beyond, the wing comes off |
|---|---:|---:|---:|
| 10,000 | 4.5 | 7.2 | 9.4 |
| 12,000 | 4.5 | 5.8 | 7.6 |
| 14,000 | 4.2 | 4.8 | 6.3 |

- **Past the limit** the airframe creaks and the aircraft shudders.
- **Well past it** one wing stays bent: you lose lift on that side, up to 20%.
- **At the extreme** an outer wing comes off.

> **NOTE**
> The operating limits are the real ones. The damage thresholds are an estimate, and drop by a fifth when you roll. Everything is repaired on the ground; with DCS invulnerability on, nothing happens.

## Take-off

![Lift-off in DCS: 84 knots after 814 feet, at 11,000 lb with flaps 20](../img/06_stacco.jpg){.larga}

![Ground run and speeds against weight](../img/06_decollo_en.svg){.larga}

| Weight, lb | Run, flaps 0, ft | Real aircraft | Run, flaps 20, ft | Real aircraft |
|---|---:|---:|---:|---:|
| 10,000 | 932 | 1,087 | 640 | 630 |
| 11,000 | 1,156 | 1,350 | 820 | 785 |
| 12,000 | 1,411 | 1,650 | 1,069 | 1,070 |
| 13,000 | 1,699 | 2,015 | 1,407 | 1,443 |
| 14,000 | 2,048 | 2,430 | 1,854 | 1,970 |

Sea level, 15 °C, no wind, dry hard runway. Heat and altitude make it longer: the engine gives less.

> **NOTE**
> Without flaps the mod gets off in a run 14-16% shorter than the real aircraft. With flaps 20 it stays within about 6% either way.

## Climb and altitude

![How fast you climb, and how long it takes](../img/06_salita_en.svg){.larga}

| Weight, lb | Rate at sea level, ft/min | Best speed, KIAS | Time to 10,000 ft, min | Ceiling, ft | Real ceiling, ft |
|---|---:|---:|---:|---:|---:|
| 10,000 | 4,127 | 126 | 2.8 | 32,600 | 32,500 |
| 12,000 | 3,238 | 130 | 3.7 | 28,050 | 28,100 |
| 14,000 | 2,577 | 134 | 4.7 | 24,050 | 23,900 |

In practice climb at 130 to 145 knots: the rate hardly changes and the lower nose lets you see ahead. Remember the 30-minute limit at military power.

## Cruise

![Miles for every 100 pounds of fuel](../img/06_crociera_en.svg){.larga}

| Altitude, ft | Weight, lb | Speed, KCAS | Fuel flow, lb/h | Miles per 100 lb | Real aircraft |
|---|---:|---:|---:|---:|---:|
| sea level | 10,000 | 160 | 561 | 28.5 | 28.1 |
| sea level | 15,000 | 188 | 756 | 24.9 | 25.7 |
| 10,000 | 10,000 | 153 | 497 | 35.8 | 36.1 |
| 10,000 | 12,000 | 162 | 568 | 33.2 | 34.2 |
| 10,000 | 15,000 | 174 | 681 | 29.7 | 30.9 |
| 20,000 | 10,000 | 136 | 426 | 43.8 | 44.3 |
| 20,000 | 12,000 | 149 | 517 | 39.5 | 39.8 |
| 20,000 | 14,000 | 161 | 617 | 35.8 | 36.3 |

> **TIP**
> Low on fuel? Climb. At 20,000 feet you go 54% further than at sea level. If you only need to wait, fly 110 knots.

### Top speed

![Altitude and stores cost knots](../img/06_velocita_massima_en.svg){.larga}

### Drag

![Where the aircraft flies with least effort](../img/06_resistenza_en.svg){.larga}

The best point, clean at 10,000 lb, is 113 knots. Below it drag rises again: flying slower takes more power. With flaps 40 the curve climbs steeply.

## Descent

| Condition levers, at 10,500 lb and idle | Speed, KIAS | Descent, ft/min |
|---|---:|---:|
| `T.O./LAND` | 130 | 1,802 |
| `T.O./LAND` | 225 | 4,389 |
| `NORMAL FLIGHT` | 225 | 3,282 |

To come down quickly: condition levers to `T.O./LAND`, power to idle, 225 knots. The propellers act as airbrakes.

## Landing

![Short final in DCS, flaps 40: touchdown at 78 knots, stopped in 736 feet](../img/06_finale.jpg){.larga}

![Ground roll with and without reverse](../img/06_atterraggio_en.svg){.larga}

| Weight, lb | Roll, flaps 0, ft | Real aircraft | Roll, flaps 20, ft | Real aircraft |
|---|---:|---:|---:|---:|
| 10,000 | 1,048 | 1,200 | 782 | 872 |
| 11,000 | 1,175 | 1,315 | 919 | 1,015 |
| 12,000 | 1,357 | 1,465 | 1,059 | 1,173 |
| 13,000 | 1,522 | 1,600 | 1,242 | 1,330 |
| 14,000 | 1,731 | 1,750 | 1,445 | 1,475 |

Full reverse and brakes, touchdown to stop, 15 °C and no wind. Braking starts 2 seconds after touchdown (estimate).

### After touchdown

Touching down does not remove the thrust: with the power levers fully back the propellers still pull as in flight. Without reverse the aircraft rolls a long way, and only below about 30 knots does the mod bring the blades to `GROUND IDLE` (estimated threshold). Full reverse also takes away lift and rudder: keep straight with the pedals and, if they are not enough, with one brake.

### If something is missing

| Flaps 20 | In the mod | Real aircraft |
|---|---:|---:|
| Brakes only, no reverse | 39 to 51% longer | 80% longer |
| Reverse only, no brakes | 76 to 118% longer | 80% longer |

> **NOTE**
> Here the mod departs from the real aircraft: without reverse it stops too well, and without brakes at heavy weight it stops too slowly. In DCS, at 11,000 lb with flaps 40, reverse and brakes took 736 feet. Brakes alone took 1351.

## One engine out

![How fast you climb and how much pedal it takes](../img/06_un_motore_en.svg){.larga}

1. Hold your speed: 110 knots at 10,000 lb, plus 5 for every 1,000 lb.
2. Pedal towards the good engine, wing banked about 5 degrees to the same side.
3. Good power lever fully forward, dead engine to `FEATHER`.
4. Flaps and gear up. If you do not climb, jettison the stores.

| Weight, lb | Climb at sea level, ft/min | Real aircraft | Climb at 4,000 ft | Real aircraft |
|---|---:|---:|---:|---:|
| 10,000 | 1,307 | 1,300 | 1,158 | 1,075 |
| 12,000 | 858 | 870 | 715 | 670 |
| 14,000 | 511 | 540 | 370 | 355 |

> **WARNING**
> With wings level at full power and 10,000 lb, the minimum control speed is 81 knots without flaps and 77 with flaps 20. Without flaps the stall comes first, with the pedal almost at its stop; with flaps 20 the pedal runs out first. In DCS the test autopilot found 82 and 77, measured without the airspeed indicator’s position error. Below that the aircraft yaws and rolls over. Reduce the good engine and lower the nose.

### No engines

Propellers feathered, clean, 130 knots: you glide about 7 miles for every 5,000 feet. With the gear down, about 5. The procedure is in [chapter 10](10_emergencies.md).

## Wind and turbulence

![Final approach in DCS with a 15-knot crosswind](../img/06_traverso.jpg){.larga}

| Crosswind | Pedal | Aileron | Test |
|---|---:|---:|---:|
| 15 knots | 61% | 40% | Flown in DCS, 95 knots |
| 20 knots | 67% | 68% | Bench |

Keep the upwind wing slightly low and use the pedals to keep the nose aligned with the runway.

Slow down in turbulence: 160 knots, or 150 when holding. These are OV-10A speeds; we have no figure for the D. In DCS, with 6 m/s turbulence, the aircraft bobs but stays docile: small touches are enough.

## How it handles

| Speed, KIAS | Maximum roll rate, °/s |
|---|---:|
| 100 | 54 |
| 150 | 101 |
| 200 | 123 |
| 250 | 126 |
| 300 | 126 |

- A full roll at 190 knots takes about 3.4 seconds at sea level. In DCS, at 7,800 feet, 3.1.
- Ailerons and rudders arrive a moment after your hand (estimate). On final move the stick a little and wait.
- Above about 120 knots full pedal moves the rudders less and less: your leg no longer beats the air (estimate).
- The propellers turn in opposite directions: with equal power you need no pedal.
- Past 10% lateral stick the spoilers rise on the down-going wing. Roll suddenly becomes brisk.
- Speed bleeds off quickly in a tight turn. Enter at 200 knots and do not go below 140.

## How close is it

The mod is compared with the charts in the real manual. Almost everywhere it is within a few percent. Here is where the gap is larger.

| Case | Mod | Real aircraft |
|---|---|---|
| Take-off run without flaps, 12,000 lb | 1,411 ft | 1,650 ft |
| Landing without reverse, flaps 20 | +39-51% | +80% |
| One-engine ceiling, 10,000 lb | 17,200 ft | 15,100 ft |
| Glide with no engines, per 5,000 ft | 7.0 miles | 8.2 miles |
| Minimum control speed with wings level, 10,000 lb | 81 knots | 84 knots |
| Speed at which the wing can pull 4.5 g | 174 knots | about 155 knots |

> **NOTE**
> Flown in DCS by the test autopilot: spins, one-engine minimum speeds, roll, full pedal, trim, tail slide, engines at negative g, damage from too many g and from too much speed. The figures match the bench. After the same number of turns, recovering from a spin takes about 10% more height in DCS.
>
> Bench-tested only: top speed, shaking beyond the limits and before the stall, control lag, overheated brakes.

## Sources

- Mod performance: bench test of the flight model, version 0.3.0, standard day.
- Take-off, landings, crosswind, turbulence, spins, one engine, negative g and damage: automatic flights in DCS.
- Limits: NAVAIR 01-OV10D-1, pages 1-59 to 1-64. Stall and spin: pages 4-4 and 11-71.
- Take-off: pages 11-11 to 11-14. Climb: 11-24, 11-33 to 11-35. Ceiling: 11-40 and 11-41. Range: 11-49 to 11-51.
- Landing: pages 11-82 to 11-85. One engine: 5-16, 11-72 and 11-73. Glide: 5-9 and 5-10, itself a manufacturer’s estimate.
- Turbulence speeds: OV-10A manual, page 6-2.
