# Procedures

![Parked with the doors open](../img/05_apertura.jpg){.apertura}

From the first switch to shutdown, in the order you will use them. Each procedure has a list to follow and, below it, the reasons why.

In flight the kneeboard shows a 6-page summary: open it with `RShift + K`. The complete lists, ready to print, are in the A5 PDF in the `Doc` folder.

> **AT A GLANCE**
> - In a hurry? `RShift + Home` starts everything for you and, on the ground, closes the doors too.
> - Manual start: `START`, at 10% rpm condition lever to `NORMAL FLIGHT`, then unlock the propellers with a touch of reverse.
> - Take-off and landing: always with the condition levers at `T.O./LAND`.
> - Gear below 158 knots, flaps 20 below 158, flaps 40 below 130.
> - Reverse only on the ground, below 100 knots and in `T.O./LAND`.

## Automatic start

This is the short way. The aircraft moves its own levers and switches, one engine after the other.

```checklist
Automatic start
## Start
Both engines .. `RShift + Home`
Left only .. `RAlt + Home`
Right only .. `RCtrl + Home`
# It does by itself: battery, engines, inverter, propeller locks, fuel transfer, yaw damper, radar altimeter, exterior lights. Wait for the end-of-start message.
## Left for you to do
Rpm, both engines .. 65 %
`GEN`, `INST PWR`, `BOOST PUMP` lights .. OUT
Doors `LCtrl + C` .. CLOSED
UHF and `TACAN` .. T/R
`FLIR MODE`, if needed `RCtrl + F` .. STBY
AN/ALE-39 `LShift + Insert` .. PWR
`MODE SEL`: `CHF` and `FLR` .. S
Gunsight brightness `RAlt + I` .. SET
Pitch trim, nose down .. ½
## Stop, on the ground or in flight
Both engines .. `RShift + End`
Left / right .. `RAlt + End` / `RCtrl + End`
```

1. Press `RShift + Home` once.
2. Read the messages: `Starting engine No. 1`, then `No. 2`.
3. Wait for `Engine start complete`.
4. Do the items the list leaves to you.

The sequence lets the battery recover before the second engine. If an engine does not reach 10% rpm within 15 seconds, or 52% within the next minute, it stops and shuts off the fuel. To stop it yourself, press `RShift + End`.

> **NOTE**
> If you have an axis for the condition levers, it takes over as soon as the lever leaves `FUEL SHUT-OFF`, that is, at 10% rpm. Keep it at `NORMAL FLIGHT`.

## Cold start

Three steps: checks, first engine, second engine. Keep them in front of you the first time; by the third you will know them by heart.

![How rpm and temperature behave in a good start](../img/05_avviamento_en.svg){.larga}

> **NOTE**
> Starting, by hand and by key, has been tested on the bench. In DCS we have only shut down and restarted one engine by key, on the ground. If something does not match what you read here, report it.

### Before power

```checklist
Cold start 1: before power
Doors, four handles `LCtrl + C` .. CLOSED
Parking brake .. PULLED
Power levers .. GROUND IDLE
Condition levers .. FUEL SHUT-OFF
Flap lever .. UP
`TRIM SELECT` .. NORM
`AIR START` L and R, guards closed .. AUTO
`FUEL EMERG SHUT OFF` L and R .. NORM
`EXT FUEL TRANS`, three switches .. OFF
`GAGE SEL` .. INT
`MSTR ARM` and `LASER ENABLE` .. OFF
`FLR CMD` .. OPERATOR
`INST PWR` .. OFF
# From a cold start the mod already hands you the aircraft in this state, doors open. Use this page as a check.
```

> **NOTE**
> Move the condition lever only once the propeller is turning, never before. That is a rule of the real aircraft: in the mod, starting with the lever already at `NORMAL FLIGHT` does no harm.

### First engine

```checklist
Cold start 2: first engine
`BATTERY` .. ON
`TEST`: `FIRE DET`, then `WARN LTS` .. LIGHTS ON
`START`, one press .. START
At 10 % rpm: condition lever .. NORMAL FLIGHT
Light-off within 15 s: EGT .. RISING
EGT peak, for 1 s .. MAX 815 °C
At 50 %: `START IGN ON` light .. OUT
Ground idle .. 65 %
`INST PWR` .. INV NO.1
`BOOST PUMP`, `INST PWR` and that engine’s `GEN` lights .. OUT
# Between attempts wait 1, 2, then 10 minutes. After the fourth, 60.
```

> **WARNING**
> No light-off within 15 s, or rpm hangs below 50 %: condition lever `FUEL SHUT-OFF`, then `START` to `ABORT`.

![Four moments to recognise on the engine instruments. In the round inset, the voltmeter](../img/05_strumenti_en.jpg){.larga}

| N. | Moment | Rpm | Temperature | Voltmeter | Lights on |
|---|---|---|---|---|---|
| 1 | `BATTERY` to `ON` | 0% | 15 °C | 24 V | `L GEN`, `R GEN`, `BOOST PUMP`, `INST PWR`, `L MTV FUEL`, `R MTV FUEL` |
| 2 | Starter turning | 10 to 50% | up to 700 °C | 0 V | `START IGN ON`, `BOOST PUMP`, `L MTV FUEL`, `R MTV FUEL` |
| 3 | First engine past 50% | 52% | about 650 °C, then up by 200 with `INST PWR` | 28 V | `R GEN`, `INST PWR`, `R MTV FUEL` |
| 4 | Both at idle | 65% | about 650 °C | 28 V | none |

#### What you see, and why

- **As soon as you press `START`** the voltmeter drops to zero and some lights go out. This is normal: the starter takes everything the battery has.
- **At 10%** the `START IGN ON` light comes on. Move the condition lever now: it is what opens the fuel.
- **After light-off** the temperature climbs to about 700 °C and then falls back.
- **At 50%** the starter drops out, the generator comes on line and the voltmeter goes to 28 V.
- **When you set `INST PWR` to `INV NO.1`** the indicated temperature jumps by about 200 °C. Nothing is wrong: without AC power the gauge reads the exhaust, with it the gauge reads the turbine.

> **TIP**
> If you forget the condition lever, the engine hangs at about 20% rpm. If there is no light-off within 15 seconds, abort and start again.

### Second engine

```checklist
Cold start 3: second engine
## Second engine
`AM SEL` on the running engine .. NO.1 / NO.2
Ammeter .. < 100 A
`START`, one press .. START
At 10 % rpm: condition lever .. NORMAL FLIGHT
Idle; `GEN` lights .. 65 %; OUT
Power levers slightly forward, then a touch of reverse `LAlt + R` .. PROPS UNLOCKED
## Switch on the rest
UHF and `TACAN` .. T/R
Radar altimeter, 3 min warm-up .. ON
`FLIR MODE`, 8 min to cool `RCtrl + F` .. STBY
`ANTI COLLISION` `LCtrl + L` .. ON
`EXT LTS MASTER`, key `L` .. EXT LTS
Altimeter .. SET
```

> **WARNING**
> Without that touch of reverse the propellers stay on the start locks and the aircraft will not move. If you add power anyway, the message "on the start locks" appears.

![Lights test: every red and amber light on](../img/05_spie.jpg)

![The start locks: the left propeller seen from above, one blade end-on and the nose to the right. 1: on the lock, blades flat, no thrust. 2: a moment of reverse. 3: free, the propeller pulls](../img/05_blocchi.jpg){.larga}

With the engine stopped, two locks hold the blades almost flat so the propeller is easy to turn. Once the engines are running they have to come off: move the power levers about a quarter of the way forward, hold `LAlt + R` for a moment and let go.

The automatic start does this for you. A manual start does not. If you forget, the message comes only when you push the power levers past a quarter of their travel.

## Taxi

```checklist
Taxi
## Before moving
Doors `LCtrl + C` .. CLOSED
Stick and pedals .. FREE
Flaps: down `F`, then up `LShift + F` .. CHECKED
Condition levers .. NORMAL FLIGHT
Press the brakes `W`: `PARK` handle .. GOES IN
## Rolling
Brakes, one touch .. CHECKED
Steering, with the pedals .. CHECKED
To slow down: reverse `LAlt + R` .. PREFERRED
Reverse while stopped .. MAX 1 min
# Steering follows the pedals up to about 25 knots; above that the nose wheel castors, and it returns to the pedals below 20. Press `LShift + S` to have it only while the button `S` is held, as on the real aircraft.
```

With the levers at `NORMAL FLIGHT` the rpm is low and the aircraft is easy to handle. If it picks up too much speed do not ride the brakes: use a little reverse. Hot brakes work less well.

![At the parking spot with the propellers turning](../img/05_parcheggio.jpg)

> **TIP**
> For a tight turn combine full pedal, inside brake and more power on the outside engine.

## Normal take-off

```checklist
Before take-off
Doors and `DOOR OPEN` .. CLOSED; OUT
`FEED` tank, full .. 248 lb
Flaps `F` .. UP / 20
Roll and yaw trim .. NEUTRAL
Pitch trim, nose down .. ½
`EXT FUEL TRANS` .. OFF
`MSTR ARM` and `LASER ENABLE` .. OFF
Turret, if the FLIR is on: `FLIR MODE` .. FWD
Condition levers `LAlt + P` .. T.O./LAND
Rpm .. 94-96 %
Red and amber lights .. OUT
```

> **WARNING**
> In `T.O./LAND` rpm stays high and power comes at once. Always take off and land this way.

```checklist
Normal take-off
Power levers forward: rpm .. 101 %
TIT / torque, within .. 1108 °C / 3282
5 knots below take-off speed .. ROTATE
Positive climb: gear `G` .. UP
Above 110 knots: flaps `LShift + F` .. UP
All up before .. 158 kt
# 3282 is the limit, not the value to expect: at 15 °C at sea level full torque is 2525.
# Crosswind: 20 knots maximum.
```

#### Take-off speed, KIAS

| Weight, lb | flaps 0 | flaps 20 |
|---|---|---|
| 10,000 | 95 | 80 |
| 11,000 | 99 | 85 |
| 12,000 | 104 | 91 |
| 13,000 | 108 | 98 |
| 14,000 | 113 | 106 |

The propellers turn in opposite directions: with the engines matched, the aircraft runs straight. In a DCS test at 11,000 pounds with flaps 20: lift-off at 85 knots after 837 feet, and 50 feet of height 1461 feet from the start of the roll.

![Just airborne, gear still down](../img/05_stacco.jpg)

> **WARNING**
> If an engine quits while the wheels are on the ground, take the power off both and brake. If you are already airborne, go to [chapter 10](10_emergencies.md#engine-failure).

## Short take-off

```checklist
Short take-off
Flaps `F` .. 20
Pitch trim, nose down .. 1
Condition levers .. T.O./LAND
Brakes `W` .. HOLD
Power levers forward: rpm .. 101 %
Brakes .. RELEASE
10 knots below STOL speed: nose .. 20° UP
Gear up, then flaps above .. 110 kt
# Maximum performance: stick full aft 5 knots early. If an engine quits at these speeds the aircraft will not climb and tends to roll over.
```

#### Speed with flaps 20, KIAS

| Weight, lb | STOL | max performance |
|---|---|---|
| 10,000 | 76 | 68 |
| 11,000 | 82 | 72 |
| 12,000 | 88 | 75 |
| 13,000 | 94 | 78 |
| 14,000 | 100 | 82 |

> **WARNING**
> At full power, below 13,500 lb, the brakes may not hold the aircraft.

![Normal and short take-off compared, from bench tests](../img/05_decollo_en.svg){.larga}

The gain comes from the propeller wash over the wing: more power, more lift. That is why the engines go to full power before you release the brakes.

The price is margin. Below the single-engine minimum speed, an engine failure cannot be saved. Use it only when the runway demands it.

## Climb and cruise

```checklist
After take-off and climb
Gear and flaps .. UP
Trim .. SET
`YAW DAMPER` `Y` .. ON
`EXT FUEL TRANS`, with tanks .. ON
Above 1000 ft AGL: condition levers `LAlt + P` .. NORMAL FLIGHT
Military power .. MAX 30 min
Then continuous power: TIT / torque .. 1034 °C / 2625
# On one engine climb at 114-125 knots depending on weight: see chapter 10.
```

#### Climb speed, KIAS

| Altitude, ft | military | continuous |
|---|---|---|
| sea level | 144 | 135 |
| 5,000 | 139 | 133 |
| 10,000 | 133 | 131 |
| 15,000 | 129 | 128 |
| 20,000 | 126 | 126 |

```checklist
Cruise and fuel
Fuel: `GAGE SEL` to `FEED`, `CTR EXT`, then .. INT
`AUX FUEL` light on with the external tank empty: `EXT FUEL TRANS` .. OFF
Oil pressure .. 90-120 psi
Compass: `COMPASS` .. SLAVED
# The `AUX FUEL` light also comes on with full internal tanks: the transfer waits for room.
```

#### Speeds, at 10,000 lb

|   | sea level | 10,000 ft |
|---|---|---|
| Best range (KCAS) | 160 | 153 |
| Endurance (KCAS) | 110 | 110 |
| Military fuel flow, lb/h | 1218 | 934 |
| Continuous fuel flow, lb/h | 1033 | 788 |

`NORMAL FLIGHT` lets the rpm drop when you reduce power: less noise, less fuel, less drag from the propellers. If you need to slow down quickly go back to `T.O./LAND`: in DCS, with the power levers back, going from 170 to 120 knots took 23 seconds instead of 42.

Full range and endurance tables are in [chapter 6](06_flight.md#cruise).

## Descent and approach

```checklist
Approach and pattern
`MSTR ARM` `M`, `LASER ENABLE`, AN/ALE-39 .. OFF
`EXT FUEL TRANS` .. OFF
Turret, if the FLIR is on: `FLIR MODE` .. FWD
Condition levers `LAlt + P` .. T.O./LAND
Below 158 knots: gear `G` .. DOWN
Flaps 20 below 158, 40 below 130 knots .. 20 / 40
`WHEELS` light .. OUT
Brakes, `PARK` handle .. IN
```

![The pattern, with speed and configuration at each point](../img/05_circuito_en.svg){.larga}

The altitudes and the base-leg speed in the drawing are convenient values of our own (estimate). The final approach speeds come from the tables below. The 120 knots downwind are what the real manual gives for touch-and-goes.

![Gear and flaps down](../img/05_configura.jpg)

The `WHEELS` light flashes if the wheels are not locked down, a condition lever is at `T.O./LAND`, and the power levers are below half travel or the flaps at 30° or more. If you see it, do not continue. With the levers at `NORMAL FLIGHT` it gives no warning: always check the three gear windows.

> **NOTE**
> Wheels first, then the last 20 degrees of flap. On the real aircraft the gear is not moved with the flaps at 40; in the mod doing so breaks nothing.

## Normal landing

```checklist
Normal landing
Sink rate at touchdown .. MAX 600 ft/min
Nose wheel .. DOWN
Below 100 knots: reverse `LAlt + R` .. FULL
With outside air above 37.8 °C, wait for .. 75 kt
Brakes, at 13,000 lb below .. 60 kt
Clear of the runway: flaps `LShift + F` .. UP
Condition levers `LAlt + P` .. NORMAL FLIGHT
```

#### Approach speed, KIAS

| Weight, lb | flaps 0 | flaps 20 |
|---|---|---|
| 10,000 | 107 | 87 |
| 11,000 | 111 | 94 |
| 12,000 | 117 | 101 |
| 13,000 | 121 | 108 |
| 14,000 | 126 | 115 |

> **WARNING**
> Never use reverse in `NORMAL FLIGHT` at landing speed: rpm collapses, TIT climbs and the engine may flame out.

![Left of the FLIR screen, at the top: 1, the approach indexer, here showing "on speed". On the panel: 2, the angle of attack in units, here 15](../img/05_angolo.jpg)

The indexer tells you whether you are slow or fast without looking at the airspeed indicator, at any weight. It lights in flight with the gear locked down. The circle in the middle means: hold that.

| Lit | Angle (estimate) | What you do |
|---|---|---|
| `V` at the top | above 16: slow | Lower the nose |
| circle | 14 to 16 | Hold that |
| inverted `V` at the bottom | below 14: fast | Raise the nose |

![On final](../img/05_finale.jpg)

![Roll-out with reverse](../img/05_corsa.jpg)

There is no need to feel for a gentle touch: the gear was made for short, rough strips. Hold the attitude, let the aircraft settle, then lower the nose.

**In a crosswind** use flaps 20 and the higher speed in the table. Keep the upwind wing slightly low and the nose straight with the pedal. In DCS, with 15 knots across, about 6 tenths of pedal and 4 tenths of stick were enough.

![Crosswind: wing low and opposite pedal](../img/05_traverso.jpg)

## Short landing

```checklist
Short landing
Weight .. MAX 13,000 lb
Condition levers .. T.O./LAND
Below 130 knots: flaps .. 40
Speed from the table .. HOLD
Descent: control it with .. POWER
At touchdown: power levers .. GROUND IDLE
Nose wheel down, then reverse `LAlt + R` .. FULL
Brakes below 60 knots .. PRESS
# Do not use these speeds on one engine: the aircraft will not hold altitude.
```

#### STOL speed, KIAS

| Weight, lb | flaps 20 | flaps 40 |
|---|---|---|
| 10,000 | 80 | 74 |
| 11,000 | 84 | 78 |
| 12,000 | 88 | 82 |
| 13,000 | 92 | 86 |

> **WARNING**
> The propeller wash is holding the aircraft up. Chop the power near the ground and it drops: reduce a little at a time.

![How much runway you need, from tests in DCS](../img/05_corsa_atterraggio_en.svg){.larga}

On final, power controls the descent and the nose controls the speed. It sounds backwards, but at these speeds that is how it works.

Do not pull reverse the instant you touch down. Get the nose wheel on the ground first, then go to full reverse. Keep straight with the pedals and, if they are not enough, with one brake: above 20 knots the nose wheel castors freely.

## Go-around

```checklist
Go-around
Power levers forward .. MILITARY
Attitude, stop the descent .. NOSE UP
Positive climb: gear `G` .. UP
If they were at 40: flaps `LShift + F` .. 20
Above 110 knots: flaps `LShift + F` .. UP
Trim .. SET
To fly the pattern again, downwind at .. 120 kt
```

> **WARNING**
> Keep the condition levers in `T.O./LAND` up to 1000 ft above the ground.

Decide early and move the power levers smoothly. With flaps 40 the aircraft climbs but hardly accelerates: raise them one step at a time.

## Shutdown

```checklist
Shutdown
Brakes `W` held, handle `RCtrl + B` .. PULLED
Flaps .. UP
`FLIR MODE`, laser, AN/ALE-39 .. OFF
UHF and `TACAN` .. OFF
Condition levers .. FUEL SHUT-OFF
At once power levers, until the props stop .. FULL REVERSE
Then power levers .. GROUND IDLE
Exterior lights .. OFF
`INST PWR` .. OFF
`BATTERY` .. OFF
Doors `LCtrl + C` .. OPEN
# The `RShift + End` key works the levers and reverse for you.
```

> **WARNING**
> On the ground do not stop the engines with `FEATHER`: the propeller stays feathered and the next manual start hangs at 45 %. The same happens if you skip the reverse. The start key fixes it: it unfeathers the propeller by itself.

Reverse during shutdown is not there to slow you down. It puts the blades back on their locks, ready for the next start.

## Night

```checklist
Night flying
## Before take-off
`WARN LTS` test `LAlt + LShift + L` .. ON
Interior lights `LCtrl + LAlt + L` .. 35-70 %
`FLOOD` .. DIM
Compass light, `STBY COMPASS` .. ON
FLIR screen, `BRT` .. LOW
Gunsight `RCtrl + I` .. LOW
`INDEXER` .. DIM
## Exterior lights
`EXT LTS MASTER`, key `L` .. EXT LTS
`WING` and `TAIL` `LShift + L` .. BRT
`ANTI COLLISION` `LCtrl + L` .. ON
`FORM`, in formation `LCtrl + LShift + L` .. DIM
Landing light, take-off and landing, key `L` .. EXT LTS & LDG LTS
Combat area: `EXT LTS MASTER` .. OFF
# With `BRT` at minimum the FLIR screen goes almost black. The key `L` cycles through off, lights, lights and landing light.
```

![The interior lights panel, on the right console, and the FLIR screen knob](../img/05_luci_notte.jpg){.larga}

| N. | Control | What it lights |
|---|---|---|
| 1 | `FLT INSTR` | The flight instruments. |
| 2 | `INSTRUMENTS` | The other instruments. When on, it dims the amber and green lights. |
| 3 | `CONSOLES` | The side panels. It also sets the red floodlights. |
| 4 | `FLOOD` | The red floodlights on the panel: `BRT`, `OFF`, `DIM`. |
| 5 | `HIGH INTENSITY` | The strong white light. |
| 6 | `STBY COMPASS` | The standby compass. |
| 7 | `INDEXER` | Brightness of the approach indexer: `MDM`, `DIM`. |
| 8 | `BRT` | The FLIR screen: down to almost black. |

![Full red lighting](../img/05_notte.jpg)

![White `HIGH INTENSITY` lighting](../img/05_notte_forte.jpg)

Red light preserves your night vision. White light is there for when a flash has dazzled you, or for reading a chart.

`LCtrl + LAlt + L` moves the first three knobs together: off, 35%, 70%, full. With the instrument lights on, the amber and green lights are dimmed; the red ones are not.

> **NOTE**
> We have tested the lights at night in flight in DCS. Night take-off and landing on the landing light alone have not been tested yet.

## Rain

```checklist
Rain
## When the rain starts
Speed with the wiper on, below .. 200 kt
`WIPER` .. ON
`WIPER` speed .. SLOW / FAST
`PITOT HEAT` .. ON
Exterior lights, key `L` .. EXT LTS
## When it stops
`WIPER`, until the blade is parked .. PARK
Then `WIPER` .. OFF
`PITOT HEAT` .. OFF
# There is no icing in the mod: `PITOT HEAT` only draws current. The wiper switches have no default key.
```

> **NOTE**
> On the real aircraft the wiper is not used on dry glass or above 200 knots. In the mod nothing gets damaged, but keep the good habit.

![The blade clears only the centre panel. A: parked, to the pilot's right. B: the other end of its travel. Beside them, the two switches](../img/05_tergicristallo.jpg){.larga}

| N. | Switch | Position | What it does |
|---|---|---|---|
| 1 | `WIPER` | `ON` | Sweeps back and forth. |
| 1 | `WIPER` | `OFF` | Stops where it is. |
| 1 | `WIPER` | `PARK` | Finishes the stroke and stops on the right. |
| 2 | Speed | `FAST` | 250 strokes a minute. |
| 2 | Speed | `SLOW` | 125 strokes a minute (estimate). |

![Low cloud and rain](../img/05_pioggia.jpg)

![The centre panel with the wiper moving](../img/05_pioggia_cabina.jpg)

When the rain stops always use `PARK` first, then `OFF`.

Raindrops on the glass depend on the DCS graphics options. We have not verified them on this aircraft yet.

## Sources

- Procedures, limits and speeds: NAVAIR 01-OV10D-1, pages 1-19 to 1-64, 3-6 to 3-17, 4-2; figures 11-6 to 11-9 and 11-56 to 11-59.
- Start timings and values: bench test of the mod’s flight model.
- Ground rolls, lift-off and touchdown speeds: automated flights in DCS with mod version 0.3.0.
