# Appendices

![The OV-10D at sunset](../img/13_apertura.jpg){.apertura}

What an abbreviation means, what the mod does not do, where the numbers come from and what you may do with it all.

> **AT A GLANCE**
> - [Glossary](#glossary): the panel abbreviations, in alphabetical order.
> - [Known limits](#known-limits): simplifications and differences from the real aircraft, in plain words.
> - [What has been tested](#what-has-been-tested): in DCS, on the bench, or not yet.
> - [Licence](#licence): the mod is free to use and change, but not to sell.

## Glossary

### Engines and propellers

| Term | Meaning |
|---|---|
| `AIR START` | Guarded switches for restarting an engine in flight |
| Condition lever | Chooses propeller rpm and shuts off the fuel |
| EGT | Exhaust gas temperature |
| `FEATHER` | Blades edge-on to the wind: a stopped propeller causes almost no drag |
| `FLIGHT IDLE` | Lowest power setting in flight |
| `GROUND IDLE` | Lowest power setting on the ground |
| MILITARY | Full power, for 30 minutes at most |
| `NORMAL FLIGHT` | Low rpm when you ask for little power: for cruise and taxi |
| NTS | Device that drives a dead engine’s propeller towards feather so it does not drag the aircraft |
| `REVERSE` | Blades turned backwards: the propeller brakes. Only on the ground |
| Start locks | Stops that hold the blades flat while the engine starts |
| TIT | Turbine inlet temperature |
| `T.O./LAND` | High rpm with power at hand: for take-off and landing |
| Torque (`TOR`) | How hard the engine turns the propeller, in lb-ft. 3282 is the military limit, not the value to expect |

### Sensor, weapons and defence

| Term | Meaning |
|---|---|
| AN/AAS-37 | The sensor under the nose: FLIR, laser and tracker |
| AN/ALE-39 | The chaff and flare dispenser |
| Chaff | Metal strips that fool radars |
| CHF, FLR | Chaff and flares, on the AN/ALE-39 panel |
| FLIR | Forward-looking infrared camera: it sees heat |
| `FWD` | Turret fixed forward |
| GPU-2/A | Pod with a three-barrel 20 mm cannon |
| LAU-10, LAU-61, LAU-68 | Rocket pods |
| M60C | 7.62 mm machine gun. There are four of them |
| `MSTR ARM` | Master armament switch |
| Sponsons | The two stub wings under the fuselage, holding guns and four stations |
| SUU-11, SUU-25 | Minigun pod; illumination flare pod |
| WP | White phosphorus: makes smoke and marks the target |

### Electrics, radio and instruments

| Term | Meaning |
|---|---|
| Angle of attack (AOA) | Angle between the wing and the oncoming air |
| BDHI | Compass with two needles: shows heading, bearing and distance |
| `GEN` | Generator |
| HF | Long-range radio |
| ICS | Intercom: chooses the radio and what you hear |
| IFF | Transponder: answers radars that ask who you are |
| `INV` | Inverter: turns direct current into alternating current for the instruments |
| KIAS, KCAS | Knots read on the instrument; knots corrected for position error |
| SRS | SimpleRadio, a separate program for talking over the radio |
| TACAN | Military radio beacon: gives direction and distance |
| `T/R` | Transmits and receives |
| UHF | The radio for the tower and other aircraft |
| VHF-FM | The two radios for talking to ground troops |

### Flying

| Term | Meaning |
|---|---|
| AFAC | Airborne forward air controller: guides other aircraft to the target |
| g | How many times heavier than normal you feel |
| MAC | Mean chord of the wing: used to say where the centre of gravity is |
| NATOPS | The official US Navy flight manual series |
| nm | Nautical mile |
| STOL | Short take-off and landing |
| VMC | Lowest speed at which the aircraft can be controlled on one engine |

## Known limits

We would rather tell you ourselves than have you find out.

**Performance that differs from the real aircraft**

| Item | Real aircraft | Mod |
|---|---|---|
| Single-engine ceiling, 10,000 lb | 15,100 ft | 17,200 ft |
| Single-engine ceiling, 12,000 lb | 10,700 ft | 12,000 ft |
| VMC with flaps 0 and wings level, 10,000, 12,000 and 14,000 lb | 84 / 91 / 99 kt | 81 / 89 / 97 kt |
| Glide with both feathered, per 5000 ft | 8.2 nm | 6.8-7.0 nm |
| Take-off roll with flaps 0, 10,000 to 14,000 lb | charts | 14-16% shorter |
| Landing without reverse, flaps 20 | 80% longer | 39-51% longer |

These are bench figures. In DCS, at 11,000 pounds with flaps 40, landing on the brakes alone took 1351 feet against 736 with reverse: almost twice as long. On the real aircraft, with flaps 40, the roll grows by 50%.

**Simplifications**

- Too much speed and too many g both break the aircraft, but the damage thresholds are estimates. Gear down too fast only shakes.
- If the fuel boost pump stops, the light comes on and that is all.
- Beyond 10 seconds at zero g or upside down, oil and fuel run short, but the times are estimates: the real manual only gives the limit.
- Smoke in the cockpit is worked out but not shown yet. A hit on the observer has no effect.
- Tyres do not burst from overheated brakes.
- There is no runaway trim, and flaps never extend on one side only. One can come off.
- Ice does not exist: `PITOT HEAT` only uses current.
- The mod sends no forces to force-feedback sticks.
- A wing bent by too many g is not visible on other computers in multiplayer.

**Controls that only half work**

| Control | What is missing |
|---|---|
| UHF function selector | With SRS, `T/R+G` also gives you guard; with the DCS radio it is still to be tested |
| VHF-FM | `RETRAN` only repeats with SRS; `HOME` gives no direction |
| HF | `USB` and `LSB` act as `AM` |
| Intercom | `INT`, `HM` and `HOT MIKE` only work with SRS |
| IFF | Replies only to SRS: DCS has no transponder. `LOW` acts as `NORM`, `M-C` does not send the altitude |
| `INTL GUNS` | One switch at `READY` is enough to fire all four guns |
| `BOMB ARM` | `TAIL` ignores the fuze you fitted: it arms the CBU-55, never the Mk 81 and Mk 82 |
| TACAN function selector | `A/A` gives no distance between aircraft |
| AN/ALE-39 panel | The jammer entry does nothing. The `P` program cannot be set (estimate) |
| `PITOT HEAT` | Only uses current |
| `COCKPIT TEMP` | Takes a little torque from the engines. Nothing changes in the cockpit |

**What only moves:** the gunsight filament switch, the two air vents, the four laser code switches, the jammers, `CALL` on the intercom, `RAD TEST` and `IFF ANT SEL`. The mouse tooltip says `(no function)`, except on the four code switches.

**Dependence on DCS.** The FLIR picture uses undocumented DCS interfaces. An update could switch it off. If so, you go back to symbology only, as explained in [chapter 2](02_installation.md#if-something-goes-wrong).

## What has been tested

![Tested in DCS, tested on the bench, not tested yet](../img/13_provato_en.svg){.larga}

"On the bench" means that the flight model runs by itself, outside DCS, and its numbers are compared with published ones. It is a serious test, but it does not replace flying.

> **TIP**
> Found something that does not add up? Note the mod version, the weight, the altitude, the speed and what you pressed. With that a fault can be repeated, and once it can be repeated it can be fixed.

## Where the numbers come from

| Document | What it was used for |
|---|---|
| NAVAIR 01-OV10D-1, OV-10D flight manual, 1982 | Cockpit, systems, procedures, limits, performance |
| NAVAIR 01-60GCB-1, OV-10A flight manual, 1980 | Carrying troops, details common to both versions |
| Tactical manual, 1992 | Use of the sensor and the weapons |
| NR70H-570, manufacturer’s tests | Centre of gravity, stability |
| NASA CR-2135 and TM X-62,320 | Aerodynamics, moments of inertia |
| MIL-F-8785C and MIL-STD-1797A | Flying qualities, turbulence |
| MIL-A-8860 | Structural strength |

The numbers come from the manuals. The sentences, drawings and lists in this manual are ours.

## The pictures

The screenshots show the mod, in DCS or in our modelling program. Some have been cropped and brightened for print. The aircraft is always ours; the terrain, buildings and soldiers belong to DCS.

## Licence

The code, models, textures, sounds and this manual are licensed under Creative Commons BY-NC-SA 4.0: attribution, non-commercial, share alike.

In short: you may use the mod, change it and pass it on for free. You must say where it comes from and use the same licence for whatever you make from it. You may not sell it, not even modified.

The order of the interfaces used for the FLIR picture is described by the public DCS-Avionics project by P. Jarosz, under the GPL-3.0 licence.

The mod contains no files from Eagle Dynamics or from other mods. DCS World is a trademark of Eagle Dynamics SA. This project is independent and not affiliated.

## Sources

- Real aircraft values in the limits table: NAVAIR 01-OV10D-1, section 11.
- Mod values: bench tests of the flight model, version 0.3.0; for the landing with flaps 40, automated flights in DCS, version 0.3.0.
