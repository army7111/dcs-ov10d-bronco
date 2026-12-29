# Systems

![Two turboprops of 1,040 horsepower each](../img/04_apertura.jpg){.larga}

How the systems work in this mod, and what they do when you touch them. This chapter gives the reasons; the checklists are in [chapter 5](05_procedures.md) and the failures in [chapter 10](10_emergencies.md).

> **AT A GLANCE**
> - The **power lever** sets power. The **condition lever** sets propeller rpm.
> - In `T.O./LAND` rpm stays between 96 and 101% even with the power levers back: that is correct. Read power on the torque gauges.
> - Started by hand and the power levers give no thrust? The propellers are on the start locks: move the power lever slightly forward and hold `LAlt + R` for a moment.
> - External tanks do not empty by themselves: check that `EXT FUEL TRANS` is `ON`.
> - Hydraulics move the gear, the flaps and the nose wheel. Brakes and flight controls do without.

## Where your left hand goes

![The pilot’s left console](../img/04_quadro_manette.jpg){.larga}

| No. | Control | What it is for |
|---|---|---|
| 1 | Power levers | Power, and reverse on the ground |
| 2 | Condition levers | Propeller rpm, fuel cut-off, feathering |
| 3 | `FLAP` lever | Flaps to 0, 20 and 40 degrees, and `HOLD` |
| 4 | `ALT FLAPS` | Flaps on the standby electric motor |
| 5 | `YAW DAMPER` | Yaw damper |
| 6 | `EXT LTS MASTER` | Master switch for the exterior lights |
| 7 | Engine panel | Starting, battery, generators, inverters |

## Engines and propellers

### Condition lever

This is the lever that surprises jet pilots. It has four positions.

![The four condition lever positions. The power levers are removed to show the levers](../img/04_leva_condizione.jpg){.larga}

| No. | Position | Fuel | What happens | When |
|---|---|---|---|---|
| 1 | `T.O./LAND` | open | Fixed rpm, close to 100% (about 96% at idle, stationary). Thrust comes at once; with power off the propeller brakes. | Take-off and landing |
| 2 | `NORMAL FLIGHT` | open | Rpm follows the power lever, from 79 to 101%. Ground idle is 65%. | Climb, cruise, taxi |
| 3 | `FUEL SHUT-OFF` | closed | Cuts the fuel only: the engine stops. | Shutdown on the ground |
| 4 | `FEATHER` | closed | Cuts the fuel and turns the blades edge-on to the wind in 2 seconds. | Engine lost in flight |

- **By key:** `LAlt + P` switches both engines between `T.O./LAND` and `NORMAL FLIGHT`.
- **On an axis:** "Condition Levers" covers those two positions only, so you cannot shut an engine down by accident.
- **To shut down:** use `RAlt + End` (left) and `RCtrl + End` (right), or the mouse on the levers.

> **WARNING**
> In flight a dead engine goes to `FEATHER`, not `FUEL SHUT-OFF`. Unfeathered blades drag and pull the nose to that side.

![Left engine shut down in DCS: blades edge-on to the wind](../img/04_elica_bandiera.jpg)

### Why the rpm does not drop

The engine has a single shaft: turbine and propeller turn together. A governor holds the rpm and changes blade pitch. Move the power lever and torque changes, not rpm.

![Rpm and torque against power lever. Torque measured static, at sea level](../img/04_giri_manetta_en.svg){.larga}

In `NORMAL FLIGHT` rpm follows the power lever: less noise and less fuel in the cruise. Ground idle is 65%.

With rpm at 100% the power is already there. From idle to full, torque reaches 95% in 4 seconds.

> **TIP**
> **The propeller as a brake.** Need to slow down quickly? Power levers to idle, condition levers to `T.O./LAND`. In DCS, from 170 to 120 knots: 23 seconds instead of 42.

### Reverse

![The same lever pushes forward or backward](../img/04_manetta_terra_en.svg){.larga}

1. Wheels on the ground, condition levers at `T.O./LAND`, below 100 knots (75 if the outside air is above 37.8 °C).
2. Power levers to idle.
3. Hold `LAlt + R`.
4. Push the power lever forward: it is now reverse that increases.
5. Bring the power lever back, then release the key.

Reverse will not engage in flight. When stopped, use it for one minute at most.

> **WARNING**
> Never slam in full reverse in `NORMAL FLIGHT` at high speed. On the test bench, at 100 knots, rpm collapses and the engine flames out. If it starts to happen, bring the lever back at once: you have about 2 seconds.

### Start locks

![From shutdown to first thrust: the left propeller seen from above, one blade end-on and the nose to the right. The arrow shows the thrust](../img/04_blocchi_passo.jpg){.larga}

| No. | Moment | What you do | The blades |
|---|---|---|---|
| 1 | Shutdown | Shut down with reverse selected. | They stop almost flat, on the lock. |
| 2 | Start | Start by hand. | Flat: little drag, so the engine starts well. But no thrust. |
| 3 | Release | Power lever slightly forward, `LAlt + R` for a moment. | They go into reverse and the lock lets go. |
| 4 | Ready | Release the key. | They take pitch: now the power lever gives thrust. |

This is the most common "fault", and it is not a fault. The rpm is there, the lever goes forward, the aircraft stays put. As soon as you pass a quarter of the lever travel, a message reminds you.

- **To release:** power lever slightly forward, `LAlt + R` for a moment, let go.
- **If you shut down without reverse,** the blades rest near feather. The start hangs at 45% rpm and runs hot. The automatic start fixes this by itself.

### Starting

![What the gauges should show during a start](../img/04_avviamento_en.svg){.larga}

The starter needs weight on wheels, `AIR START` at `AUTO` and electrical power. Start one engine at a time.

| What you see | What it means | What you do |
|---|---|---|
| Rpm stuck at 20%, about 450 °C | Condition lever forgotten | Lever to `NORMAL FLIGHT` |
| Temperature above 815 °C before 50% | Hot start: the turbine is being damaged | Cut it: lever to `FUEL SHUT-OFF` |
| Temperature jumps at 50% | The gauge changes probe | Nothing, this is normal |
| Lights and gauges go dark | The battery is busy with the starter | Nothing, they come back |

> **WARNING**
> `ABORT` stops the starter and the ignition. Only the condition lever shuts off the fuel.

The starter burns out after about 2 minutes of near-continuous use (estimate). The real rule is more careful: 15 seconds at a time, with pauses of 1, 2 and 10 minutes, and an hour after the fourth attempt.

### Engine limits

| Rating | TIT, °C | Torque, lb·ft | For how long |
|---|---:|---:|---:|
| Continuous | 1034 | 2625 | no limit |
| Military | 1108 | 3282 | 30 min |
| Transient | 1129 | 3348 | TIT 1 min, torque 45 s |
| Starting | 815 (EGT) | – | 1 s |

- **Rpm:** 101% with no limit, up to 103% for 1 minute, up to 105% for 5 seconds.
- **During a start** the limit is on exhaust gas temperature (EGT): below 50% rpm that is what the gauge shows.
- **`TIT` light,** with a tone: on at 1125 °C.
- **`TOR` light:** on at 3282 lb·ft.
- **Oil:** 48 to 120 psi. In the mod you will see 58 psi at idle and 100 at full rpm.

> **WARNING**
> The turbine remembers. The first minute at 1129 °C leaves no mark; each further minute takes 10% of power, until 40% is left (estimate). The hotter it runs, the faster it goes. Only a repair on the ground fixes it.

### Heat and altitude

![The torque to expect with the lever fully forward](../img/04_coppia_caldo_en.svg){.larga}

**3282 lb·ft is the limit, not the value to expect.** The engine only gets there in freezing cold. With the lever fully forward the real torque is lower, and it drops with heat and altitude:

| Temperature at sea level | 0 °C | 15 °C | 30 °C | 40 °C |
|---|---:|---:|---:|---:|
| Torque, lb·ft | 2780 | 2525 | 2240 | 2040 |

At the same temperature take off about 95 lb·ft per 1000 feet, up to 6000. If you read 2500 on take-off on a mild day, the engine is fine.

Before take-off compare torque with the chart. If it is much lower, the engine is damaged or the cabin air `TEMP` knob is pulled: it bleeds the engine and costs up to 150 lb·ft.

## Electrical system

![From generators to buses, from buses to instruments](../img/04_elettrico_en.svg){.larga}

### What is left on battery alone

| Works | Does not work |
|---|---|
| Gear, flaps, trim | Yaw damper |
| Torque, attitude, compass, fuel | TACAN, HF, gunsight, sensor, weapons |
| Most warning lights | UHF and VHF-FM radios, exterior lights, until you set `BATTERY` to `EMERG` or put the gear handle down |

On its own the battery lasts 20 minutes, or 4 starts. With generators on line it recharges in 20 minutes. On the ground it never drops below 35%: a convenience of this mod.

### Generators

Each generator comes on line by itself when its engine passes 50% rpm, and `L GEN` or `R GEN` goes out. If the light stays on, move the switch to `RESET`.

> **TIP**
> Everything works on a single generator. Before starting the second engine, wait for the ammeter to fall below 100 A.

### What the gauges do without power

- Torque and angle of attack drop to **zero**.
- Fuel, flap and trim gauges **freeze at the last value**: do not trust them.
- The gear windows show **stripes**.
- The attitude indicator shows its flag.

## Fuel

![Internal and external tanks, seen from above](../img/04_carburante_en.svg){.larga}

The centre station can also carry a 230-gallon tank. Internal capacity is 1,622 lb: on two engines at 10,000 feet, at the best-range speed, about three hours with no reserve.

### External tank transfer

1. After take-off check that `EXT FUEL TRANS` is `ON`. It is already on after an automatic start, or if you begin the mission with engines running or in the air; after a manual start you switch it on yourself: left `LAlt + 1`, centre `LAlt + 2`, right `LAlt + 3`.
2. Check: with `GAGE SEL` at `INT` the gauge stays full.
3. The `AUX FUEL` light comes on when fuel stops flowing: tank empty, or internal tanks still full.
4. When the tank is empty, or before landing, go back to `OFF`.

> **NOTE**
> After 10 seconds running dry the pump stops. To restart it, leave it `OFF` for 60 seconds, then `ON`: flow resumes after another 60 seconds.

### Reading the gauge

| `GAGE SEL` | What it measures | Full |
|---|---|---|
| `FEED` | Centre tank, the one feeding the engines | 248 lb |
| `INT` | All internal tanks | about 1,750, and about 50 when empty |
| `CTR EXT` | Centre external tank | depends on the tank |

The `INT` reading is slightly off on purpose, like the real one: it shows 1,750 lb when full, but 1,622 are usable. There is no reading for the external wing tanks: when they are empty, the `AUX FUEL` light tells you.

> **WARNING**
> `FUEL LOW` comes on with 220 lb in the centre tank. `FUEL FEED` with 50 lb: the engines are about to stop.

## Hydraulic system

![One pump, three users and the three fallbacks](../img/04_idraulico_en.svg){.larga}

The pump runs when you ask for something, then stops. A green `HYD PUMP` light for a few seconds is normal. `HYD PRESS` is a failure.

## Flaps and landing gear

![Flaps up, at 20 and at 40 degrees. Below, the indicator: the pointer shows the flaps, the three windows the gear](../img/04_flap_carrello.jpg){.larga}

| No. | Flap lever | Flaps | Maximum speed | Gear windows |
|---|---|---|---|---|
| 1 | `UP`, cruise | 0° | 350 kt | `UP`: up and locked |
| 2 | `T/O`, take-off and normal final | 20° | 158 kt | Stripes: moving, or no power. Red light in the handle |
| 3 | `DOWN`, short landing | 40° | 130 kt | `DN`: down and locked |

The gear takes 7 seconds to come down and 10 to go up. Its limit is 158 knots. Beyond a limit the aircraft shakes to warn you.

### Flaps

- `F` lowers one step, `LShift + F` raises.
- `HOLD`, between `UP` and `T/O`, stops the flaps where they are: reach it with the mouse only.
- If the hydraulics are dead: lever to `HOLD`, then `ALT FLAPS` to `DOWN`. Sixty seconds for 40 degrees.

### Landing gear

- `G` moves the handle, but not on the ground. If you raise the handle with the mouse on the ground, the gear retracts as soon as the wheels leave it.
- The doors open, the legs pass, the doors close again.
- Without hydraulics: handle down below 120 knots. The gear falls and locks. It will not retract again.

> **NOTE**
> **The `WHEELS` light** flashes when the gear is not locked, at least one condition lever is at `T.O./LAND` and the power levers are below half travel (or flaps at 30° or more). In `NORMAL FLIGHT` it **does not warn you**.

### Brakes and steering

- **Brakes:** `W`. Hard use heats them, and the hotter they get the less they hold: at worst 40% of the force is left (estimate).
- **Parking brake:** press the brakes, `RCtrl + B`, release the brakes. To let it off, press the brakes hard.
- **Nose wheel:** follows the pedals, 55° when stopped and less with speed. Above about 25 knots it castors freely; it returns to the pedals below 20.
- **Steering like the real aircraft:** `LShift + S`. From then on the nose wheel steers only with `S` held.

## Flight controls

### Trim

| Axis | Keys | Alternate |
|---|---|---|
| Pitch | `RCtrl + .` / `RCtrl + ;` | `ALT ELEV & AIL TRIM` |
| Roll | `RCtrl + ,` / `RCtrl + /` | `ALT ELEV & AIL TRIM` |
| Yaw | `RCtrl + Z` / `RCtrl + X` | `ALT RUD TRIM` |

Full travel takes 10 seconds: use short taps. Pitch trim removes up to 20 pounds of stick force each way (above 150 knots this is an estimate). At high speed that is a lot: full nose-up at 300 knots takes you past the g limit by itself. If normal trim fails, set `TRIM SELECT` to `ALT`: the alternate switches take over and the stick hat is cut out.

`LCtrl + T` re-centres everything. The real aircraft has no such thing.

> **NOTE**
> The stick works by force. The faster you go, the harder you pull for the same deflection: full travel stands for 42 pounds. That is why the controls feel heavy at 300 knots.

### Yaw damper

![Same pedal kick, with and without the damper](../img/04_smorzatore_en.svg){.larga}

Key `Y`. It works in flight only and needs at least one generator. Without it the aircraft is still stable, but the tail wags more: you notice when aiming.

### Stall warning and angle-of-attack lights

![For each case, the indexer beside the gunsight and the lights on the nose gear leg, which are seen from the ground](../img/04_luci_aoa.jpg){.larga}

| No. | Angle of attack | Indexer | From the ground | What you do |
|---|---|---|---|---|
| 1 | above 16 units: too slow | top symbol | green | Lower the nose or add power. |
| 2 | 14 to 16 units: right | circle in the middle | amber | Hold that. The centre is 15. |
| 3 | below 14 units: too fast | bottom symbol | red | Take power off or raise the nose. |

They light only in flight, with the gear locked down.

The pedals shake about 4 knots before the stall. The warning needs the primary bus and is silent on the ground.

## Lights

| Lights | Key | Positions |
|---|---|---|
| Master switch and landing light | `L` | `OFF` / `EXT LTS` / `EXT LTS & LDG LTS` |
| Wing and tail | `LShift + L` | `OFF` / `DIM` / `BRT` |
| Anti-collision | `LCtrl + L` | `OFF` / `ON` |
| Formation | `LCtrl + LShift + L` | `OFF` / `DIM` / `BRT` |
| Cockpit lettering and gauges | `LCtrl + LAlt + L` | Four levels, one per press |
| Light test | `LAlt + LShift + L` | Hold |

> **NOTE**
> Exterior lights need the master switch first. With the `INSTRUMENTS` knob on, the amber and green lights dim to 25% (estimate): keep it off by day or you will miss them. The red ones stay at full brightness.

### Night vision goggles

`RShift + H` puts the night vision goggles on and off. `RShift + RCtrl + H` and `RShift + RAlt + H` turn their gain up and down.

On VMO-2's OV-10Ds, in the mid eighties, the pilot wore them to see the terrain while the observer looked for targets with the sensor. In the mod they also work from the rear seat: that is a simplification.

> **TIP**
> Cockpit lights blind the goggles. Before you put them on, turn down the instruments, consoles, gunsight and sensor screen.

## Air, wiper and doors

| Control | In the mod |
|---|---|
| `TEMP` | Costs engine torque when pulled, up to 150 lb·ft |
| `BLEED AIR` `EMERG OFF` | Stops smoke in the cockpit, which the mod does not show yet |
| `RAM AIR`, `CKPT AIR/DEFR` | They move, with no effect |
| `PITOT HEAT` | Draws current in flight. Icing is not simulated |
| Wiper | `FAST` 250 strokes a minute, `SLOW` half that (estimate). Finish with `PARK` |
| Doors `LCtrl + C` | On the ground, below 30 knots |
| Cargo door `RAlt + C` | On the ground, stopped. See [chapter 11](11_cargo.md) |
| Oxygen | Not simulated |
| Circuit breakers | For show only, except `NO. 3 INV` in the rear |

## Warning lights

![The pilot’s lights, all lit for the test](../img/04_spie.jpg){.larga}

| No. | Light | Comes on when |
|---|---|---|
| 1 | `WHEELS` | You seem to be landing and the gear is not locked |
| 2 | `FIRE` | Fire in the engine the arrow points to |
| 3 | `TOR`, `TIT` | Torque above 3282 lb·ft; temperature above 1125 °C |
| 4 | `LOW` | You are below the height set on the radar altimeter |
| 5 | `BOOST PUMP` | Boost pump stopped. Goes out with the first generator |
| 6 | `START IGN ON` | Ignition on, during a start |
| 7 | `FUEL FEED` | Less than 50 lb in the centre tank |
| 8 | `L GEN`, `R GEN` | Generator off line |
| 9 | `FUEL LOW` | Less than 220 lb in the centre tank |
| 10 | `L CHIP`, `R CHIP` | Metal in the oil: the engine is wearing out, usually because the oil is gone |
| 11 | `INST PWR` | No AC power to the instruments: try `INV NO.2` |
| 12 | `MTV FUEL` | Engine below 50% rpm: normal during a start |
| 13 | `AUX FUEL` | Transfer on, but no fuel flowing |
| 14 | `DOOR OPEN` | Cargo door open |

The `IFF` light means that the mode 4 codes are lost or the IFF has failed: see [chapter 7](07_radio_navigation.md#mode-4). `HYD PUMP` and `HYD PRESS` are on the pedestal and are explained under hydraulics.

## What is simplified

- The battery never runs fully flat on the ground.
- A failed boost pump lights its lamp, but the engine keeps running.
- At zero g or inverted, beyond 10 seconds, the oil runs short: after 14-17 seconds the propeller moves towards feather, after 23-27 the engine stops. The times are estimates; the 10-second limit is real.
- A flap cannot jam on one side only. It can come off if you go too fast with flaps down.
- Slow damage (turbine, brakes, starter) uses our own thresholds, marked as estimates.

## Sources

- How the systems work: the mod’s code, version 0.3.2.
- Engine limits, starter times and electrical system: NAVAIR 01-OV10D-1, pages 1-19 to 1-31, 1-59 to 1-61, foldout FO-2.
- Hot-day torque: NAVAIR 01-OV10D-1, fig. 11-10, page 11-15.
- Start, rpm, thrust and damper curves: bench test of the flight model.
- Slowing from 170 to 120 knots: automatic flight in DCS.
