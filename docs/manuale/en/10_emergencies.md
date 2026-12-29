# Emergencies

![Fire in the left nacelle](../img/10_apertura.jpg){.apertura}

Everything in this chapter really happens in the mod: from a hit, from a mistake of your own, or from a failure set in the mission editor.

Fly the aircraft first. Then read the light. Then move one lever only, the right one.

> **AT A GLANCE**
> - `FIRE` on: condition lever to `FEATHER`, then `FUEL EMERG SHUT OFF` on the same side. There are no fire bottles.
> - Engine out: power on the other one, pedal, feather, 120 knots.
> - One generator is enough for everything. With neither, you have about 20 minutes of battery (estimate).
> - Gear without pressure: handle down, below 120 knots, and wait.
> - To eject: `LCtrl + E` three times.

## What a warning light means

![The lights lit for the test. `WHEELS` is in the middle of the instrument panel, `HYD PRESS` on the pedestal.](../img/10_spie_mappa.jpg){.larga}

| N. | Light | Comes on when | What you do |
|---|---|---|---|
| 1 | `FIRE` | there is fire in the nacelle | [Fire](#fire) |
| 2 | `TIT` | the turbine goes above 1125 °C | Reduce power |
| 3 | `TOR` | torque goes above 3282 lb-ft | Reduce power |
| 4 | `CHIP` | there is metal in the oil | [Oil](#oil-and-fuel) |
| 5 | `GEN` | the generator is off line | [Electrical failure](#electrical-failure) |
| 6 | `INST PWR` | the instruments have lost their power | `INST PWR` to `INV NO.2` |
| 7 | `HYD PRESS` | you ask for pressure and none arrives | [Hydraulic failure](#hydraulic-failure) |
| 8 | `WHEELS` | about to land, gear not locked | [Gear](#gear-will-not-extend) |
| 9 | `BOOST PUMP` | pump stopped, or both generators out | Land. In the mod the engine keeps running |
| 10 | `FUEL LOW` | less than 220 lb remains | Land |
| 11 | `FUEL FEED` | less than 50 lb remains | Land now |
| 12 | `AUX FUEL` | the external tank has stopped delivering | `EXT FUEL TRANS` to `OFF` |
| 13 | `DOOR OPEN` | the cargo door is not closed | [Cargo door](#cargo-door-open-in-flight) |
| – | `IFF` | the IFF has lost its mode 4 codes, or has failed | Nothing: [IFF](07_radio_navigation.md#mode-4) |

![The lights at night, in DCS](../img/10_spie_notte.jpg)

> **NOTE**
> The lights work on the battery alone. Once the battery is flat they stay dark: at that point a light that is out does not mean all is well. Test them with `LAlt + LShift + L`; `HYD PRESS` is not part of the test.

## Fire

**You recognise it by:** the red `FIRE` light and smoke from the nacelle. On the real aircraft, sometimes, smoke in the cockpit too.

```checklist
`FIRE` light in flight
Power lever, engine on fire .. FLIGHT IDLE
Condition lever, same engine .. FEATHER
`FUEL EMERG SHUT OFF`, same side .. SHUT OFF
Good engine .. MILITARY
Still burning, below 158 knots: gear .. DOWN
If it does not go out .. EJECT
```

> **WARNING**
> There are no fire bottles. Only `FUEL EMERG SHUT OFF` cuts the fuel feeding the fire, and it needs power: use it before switching the battery off.

![What happens if you wait](../img/10_incendio_en.svg){.larga}

The condition lever shuts off the fuel at the engine. `FUEL EMERG SHUT OFF` shuts it off further upstream, and that is what starves the fire. You need both.

The fire may still not go out. If the light stays on after the procedure, get ready to eject. First you lose the engine, then the wing.

Gear down protects the tyre, which would otherwise burst inside the burning nacelle.

### Smoke in the cockpit and fire on the ground

```checklist
Fire or smoke
## Smoke in the cockpit
`BLEED AIR`, damaged side .. EMERG OFF
If no change: other side .. EMERG OFF
## Fire on the ground
Condition levers .. FUEL SHUT-OFF
`FUEL EMERG SHUT OFF` L and R .. SHUT OFF
`BATTERY` .. OFF
```

> **NOTE**
> The smoke list is the one for the real aircraft. The mod works out the smoke in the cockpit but does not show it yet: you will not see it come in or clear.

On the ground, after the list, open the doors with `LCtrl + C`.

## Engine failure

**You recognise it by:** the nose swinging to one side, rpm falling, torque at zero.

```checklist
At once
Good engine .. MILITARY
Pedal and stick towards the good engine .. STRAIGHT
Gear `G` .. UP
Feather the dead engine: left `RAlt + End`, right `RCtrl + End` .. FEATHER
Above 110 knots: flaps `LShift + F` .. UP
Accelerate to .. 120 kt
`FUEL EMERG SHUT OFF`, dead engine .. SHUT OFF
Stores, if you cannot climb `LCtrl + LShift + J` .. JETTISON
```

> **WARNING**
> During the take-off roll: power levers back, brakes, gentle reverse. Airborne below 120 knots: nose down, climb straight ahead to 1000 ft.

![One engine: what to hold and how fast](../img/10_un_motore_en.svg){.larga}

The propeller of a dead engine causes a lot of drag. An automatic device drives it towards feather at once, but not all the way: you finish the job with the lever. Two seconds later it has stopped.

![The left propeller stopped and feathered](../img/10_elica_ferma.jpg)

```checklist
Both engines out
Glide, both feathered .. 130 kt
Distance per 5000 ft (estimate) .. 7 nm
```

### Landing on one engine

```checklist
Single-engine landing
Downwind, at least 1000 ft .. MIN 120 kt
Flaps .. UP
Gear, abeam the runway threshold .. DOWN
Condition lever, good engine .. T.O./LAND
Final: speed from the table .. HOLD
Reverse, gently .. PEDALS READY
# The mod is more forgiving than the real aircraft: on one engine it climbs better and stays controllable a few knots slower.
```

#### Single-engine speeds, KIAS

| Weight, lb | blue line, flaps 0 | blue line, flaps 20 | minimum approach |
|---|---|---|---|
| 10,000 | 114 | 105 | 110 |
| 11,000 | 117 | 108 | 115 |
| 12,000 | 120 | 112 | 120 |
| 13,000 | 123 | 115 | 125 |
| 14,000 | 125 | 119 | 130 |

The **blue line** is the speed that gives the best climb on one engine. If an engine stops on take-off: gear up, propeller feathered, and hold that speed. With flaps at 20 you climb less: raise them above 110 kt and move to the first column.

Leave the gear until last: with gear and flaps out there is little climb left. Once you decide to land, do not change your mind below 300 feet. On the test bench, at 10,000 pounds, a go-around started at 300 feet lost 77 of them.

## Restarting in flight

Only if the engine stopped without damage and without fire.

```checklist
In-flight restart
## By hand
Altitude, below .. 20,000 ft
Fire or engine damage .. NONE
`FUEL EMERG SHUT OFF` .. NORM
Condition lever .. FUEL SHUT-OFF
Power lever, that engine .. FLIGHT IDLE
`AIR START` guard: open; switch .. ON
Propeller turning, 10 % rpm: condition lever .. NORMAL FLIGHT
Light-off: temperature .. RISES
Above 50 %: `AIR START` .. AUTO
`GEN` light .. OUT
## By key
Left engine .. `RAlt + Home`
Right engine .. `RCtrl + Home`
```

> **WARNING**
> Never restart an engine that has been on fire. With the lever at `FEATHER` the engine will not start. Above 20,000 feet it does not relight: descend first.

The easiest way is the key: it opens the guard, waits for the propeller to turn and moves the lever for you. By hand, on the bench, light-off comes after 2-3 seconds and in about 16 the engine is back above 50% rpm.

## Electrical failure

**You recognise it by:** `GEN` lights, voltmeter below 28 V, sensor or TACAN dead.

```checklist
Electrical failures
## One `GEN` light
Generator switch, hold .. RESET
If the light stays on .. TRIP
The other generator carries everything .. CONTINUE
## Both `GEN` lights
Generators L and R .. RESET
If they stay off: `BATTERY` .. EMERG
Exterior lights, if you can .. OFF
Land within (estimate) .. 20 min
## `INST PWR` light
`INST PWR` .. INV NO.2
Attitude and instruments .. RETURN
```

#### Without generators

| Lost | Kept with `BATTERY` `EMERG` |
|---|---|
| FLIR and laser | UHF radio |
| TACAN | exterior lights |
| weapons and yaw damper | instruments (`INV NO.1`) |

Which bus feeds what is explained in [chapter 4](04_systems.md#electrical-system).

Lowering the gear handle does the same as setting `BATTERY` to `EMERG`: it brings the secondary loads back. If you lose the second inverter, set `TACAN PWR` to `ALT` to get the TACAN back.

## Hydraulic failure

**You recognise it by:** the `HYD PRESS` light while you move the gear, the flaps or the nose wheel.

Hydraulics move only three things: gear, flaps and steering. Stick, pedals and brakes always work.

```checklist
Hydraulic and flap failure
## `HYD PRESS` light
Gear: see the next section .. FREE FALL
Flaps: alternate method, below .. ALT FLAPS
Nose wheel steering .. LOST
On the runway: pedals, then brakes .. AVAILABLE
# The light comes on only while you move gear, flaps or steering: that is when the pressure is missing.
## Flaps on the alternate system
Speed, 20 / 40 degrees .. < 158 / 130 kt
Flap lever .. HOLD
`ALT FLAPS` .. DOWN
At the setting you want: `ALT FLAPS` .. HOLD
Time to 40 degrees, up to .. 60 s
```

> **WARNING**
> Go-around: hold `ALT FLAPS` at `UP` to raise them. The gear, however, will not come back up.

## Gear will not extend

```checklist
Gear will not extend
## `WHEELS` light flashing
Speed, below .. 120 kt
Gear handle `G` .. DOWN
Level flight, wait for it to lock .. HOLD 120 kt
`WHEELS` light out; three windows .. DN
Gear handle .. DO NOT TOUCH
# Without pressure the legs fall by gravity. Above 120 knots the airflow holds them back and they do not lock.
## After a free fall
Nose wheel steering .. LOST
Keep straight with pedals and brakes .. READY
Longest runway you can reach .. CHOOSE
```

Without pressure, speed decides everything. Slow down below 120 knots, stay level and give it time to come down: about 7 seconds (estimate).

> **WARNING**
> After a free fall the gear will not come back up. If you go around, you will be flying with the wheels out.

## Oil and fuel

```checklist
Oil and fuel
## `CHIP` light or low oil
Oil pressure .. < 48 psi
Power lever, that engine .. FLIGHT IDLE
Condition lever, before it seizes .. FEATHER
Time you have, about (estimate) .. 60 s
Then: "Engine failure" section .. FOLLOW
## `FUEL LOW` light
Remaining, less than .. 220 lb
At continuous power, sea level, about .. 12 min
Nearest runway .. NOW
`EXT FUEL TRANS`, if tanks remain .. ON
## `FUEL FEED` light
Remaining, less than .. 50 lb
Land or eject with the engines running .. NOW
```

The tanks seal themselves if the hole is small, but it takes a couple of minutes (estimate). If they keep leaking, the lighter wing rises: correct with roll trim.

## Too many g

![How many g the aircraft can take at each weight](../img/10_carico_g_en.svg){.larga}

The airframe warns you. First it creaks, then the wing stays bent and the aircraft pulls to one side. Beyond that an outer wing comes off. With a roll under way the margins shrink by a fifth.

![Outer wing lost](../img/10_ala_persa.jpg)

If the aircraft pulls to one side after a pull-out, do not pull hard again. Slow down and go home with gentle turns.

## Stall and spin

#### Stall speed at 1 g, KIAS, power off (real manual, fig. 4-1)

| Flaps and gear | 10,000 lb | 12,000 lb | 14,000 lb |
|---|---|---|---|
| 0, up | 84 | 92 | 99 |
| 0, down | 91 | 100 | 109 |
| 20, down | 76 | 88 | 98 |
| 40, down | 68 | 79 | 90 |

```checklist
Stall and spin
## Stall recovery
Stick .. FORWARD
Power levers forward together .. MILITARY
Wings level, using the pedals .. RECOVER
## Spin recovery
Power levers .. FLIGHT IDLE
Pedal against the rotation .. FULL
Stick, slightly forward .. AILERONS NEUTRAL
Gear and flaps .. UP
Rotation stopped: pedals .. NEUTRAL
Pull out gently .. BELOW 4.5 g
```

> **WARNING**
> Intentional spins are prohibited. Getting back to level flight takes, on the bench, 1500 to 1750 ft after three turns and 3050 to 3200 after six; in DCS, after six turns, about 3400. The real manual says about 2500.

Before the stall the pedals shake and the airframe buffets. Ease the stick forward at once: on the bench, at 10,000 lb, you lose about 85 feet clean and about 100 with flaps 40.

## Combat damage

Hits land on a specific part: engines, tanks, control cables, wings, tail, instruments.

| What is hit | How you notice | What you do |
|---|---|---|
| One aileron cable | weak roll to one side | wide turns, more speed |
| One tail cable | almost nothing: there is another | go home |
| Both tail cables | no pitch or yaw control | eject |
| One fin | the nose slides about | it still flies, go easy on the pedals |
| Tailplane | the aircraft does not respond | eject |
| Pitot tube | airspeed wrong or frozen | use angle of attack and power |
| Gyro | horizon tilting slowly, with no flag | trust the real horizon |
| Wounded pilot | heavier controls | go home |

![One fin lost: the aircraft still flies](../img/10_deriva.jpg)

![Holes and scorch marks](../img/10_colpi.jpg)

![The stump of a wing](../img/10_moncone.jpg)

**Controllability check.** Before landing with damage, climb if you can and put the gear and flaps down. Slow down a little at a time until the controls only just respond. Add 10 knots: that is your speed on final.

On the ground, the DCS repair makes everything new again.

## Cargo door open in flight

**You recognise it by:** the `DOOR OPEN` light and a regular vibration. If the door has been [removed for a drop](11_cargo.md#dropping-paratroopers) the light is on all the same: that is not an emergency.

```checklist
Cargo door open in flight
Speed .. REDUCE
Flaps .. LEAVE AS THEY ARE
Approach and landing .. FLAPS 0
Stopped, on the ground: `RAlt + C` .. CLOSED
```

The flaps can strike the door. If you really must lower them, the inner left flap may be damaged (estimate).

## Dropping the stores

`LCtrl + LShift + J` drops everything that is hanging except the AIM-9s and GPU-2/As, in flight only. `LCtrl + LAlt + J` pulls the handle that releases the sponson stations, GPU-2/As included. Set `BOMB ARM` to `SAFE` first, or the bombs may fall armed. With tanks, stay level and below 150 knots.

The details are in [chapter 8](08_weapons.md).

## Ejecting

```checklist
Ejection
## Eject
Three times in a row .. `LCtrl + E`
## If you have time
Wings .. LEVEL
Nose .. CLIMBING
Speed .. REDUCE
Area below .. CLEAR
`LCtrl + E` `LCtrl + E` `LCtrl + E` .. EJECT
# In the mod only the pilot leaves. On the real aircraft the observer goes first.
```

> **WARNING**
> Decide early. Diving or inverted you need far more height: hundreds of feet in a 60° dive, a few tens in level flight.

![The sequence](../img/10_lancio_en.svg){.larga}

Do not wait for the last moment: every second in a dive takes away the height you need.

| On the real aircraft, after the command | What happens |
|---|---|
| 0.4 s | The observer leaves |
| 0.8 s | The pilot leaves, even if the rear seat is empty |
| Clear of the cockpit, below 10,000 ft and 200 kt | The parachute opens at once |
| Clear of the cockpit, higher or faster | The parachute waits 2 s |

You cannot bail out without the seat: the parachute is part of it.

> **NOTE**
> Hold `LCtrl` and tap `E` three times quickly. If you tap slowly, DCS does not count it.
>
> In DCS we have tested ejecting while parked on the runway, and at 1,500 ft and 150 kt. The panel above your head breaks, the seat leaves on its rocket, then the man separates and comes down under the parachute. Only the pilot leaves and the observer stays on board: DCS does the same with the other two-seaters we tried, the C-101 and the MB-339.
>
> What the mod lacks: the safety pins and a handle to pull with the mouse. Ejecting only the observer is not possible either.

## Practising

In the mission editor the aircraft has 32 failures you can program: engines, oil, fires, leaks, generators, inverters, hydraulics, flaps, steering, cables, instruments, radio, IFF and sensor. Choose one, give it a time and a probability, then fly as if nothing were wrong.

Of these 32 we have tested two in DCS: the left engine fire and the fuel leak on the left. We have also tested damage to the wings and tail. Everything else, for now, has only been tested on the bench or is still to be tested.

## Sources

- Actions, lights and limits: NAVAIR 01-OV10D-1, section 5; pages 1-12, 1-14, 1-21 to 1-32, 1-43 to 1-50, 1-62, 4-3 to 4-8, 11-69.
- Fire, tank, seizure, battery and gear free-fall times: estimates written in the mod’s code.
- Effects of damage: automated flights in DCS and bench tests, mod version 0.1.0. Spins and single-engine go-around: done again with mod version 0.3.0.
