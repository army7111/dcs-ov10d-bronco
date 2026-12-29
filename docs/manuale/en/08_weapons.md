# Weapons

![SUU-11 gun pods firing: the tracers show at lower left.](../img/08_apertura.jpg){.larga}

> **AT A GLANCE**
> - Nothing fires until you have all three: gear up, one generator on line, `MSTR ARM` at `ON`.
> - The trigger (`Space`) is only for the four machine guns.
> - Everything else goes with the weapons button (`RAlt + Space`), from the stations you selected.
> - `FIRE` shoots, `DROP` releases. At `DROP` the whole rocket launcher falls off too.
> - Bombs: `BOMB ARM` at `NOSE & TAIL`, or they fall without exploding.
> - To get rid of your stores in flight: `STORES EMER REL`, `LCtrl + LShift + J`. AIM-9s and GPU-2/As stay on. Set `BOMB ARM` to `SAFE` first, or the bombs explode.

## The stations

![What each station can carry, and its weight limit.](../img/08_stazioni_en.svg){.larga}

There are seven stations: five under the fuselage and sponsons, two under the wings. The sponsons are the two stub wings low on the fuselage sides; the machine guns are inside them.

![The symbols used in this chapter.](../img/08_legenda_en.svg){.larga}

The wing pylons appear only when you load something under the wings, and stay on after launch. The pair weighs 132 pounds.

The weight limit in the figure is the one in the manual. The mod does not enforce it: a full LAU-61 or LAU-10 can exceed 600 pounds and still loads.

| Store | 1 and 5 | 2 and 4 | 3 | Wings |
|---|---|---|---|---|
| LAU-68, 7 rockets | yes | yes | no | yes |
| LAU-61, 19 rockets | yes | yes (*) | no | no |
| LAU-10, 4 Zuni | yes | yes (*) | no | yes |
| SUU-25, 8 flares | yes | yes (*) | yes | no |
| SUU-11, gun pod | yes | yes | no (**) | no |
| GPU-2/A, gun pod | no | yes (***) | no | no |
| CBU-55 | yes (****) | yes (*) (****) | yes (****) | no |
| Mk 81, Mk 82 | yes | yes | yes | no |
| AIM-9L, AIM-9M | no | no | no | yes |
| 150 or 230 gal tank | no | no | yes | no |
| 100 gal tank | no | no | no | yes |

(*) Not with a 150 or 230 gallon tank on station 3. For the 230 this is an estimate.

(**) The manual allows it, but on the D the FLIR turret sits in the line of fire.

(***) Only with the stations next to it empty: 1 and 3 for station 2, 3 and 5 for station 4.

(****) Never on two stations next to each other: 1, 3 and 5, or 2 and 4. The manual allows five only with folded fins, and our model has them open.

### How much they weigh and how much they slow you

| Store | Full, lb | Empty, lb | Drag, on its own |
|---|---|---|---|
| Mk 81 | 260 | - | 4 |
| Mk 82 | 531 | - | 5 |
| LAU-68 | 186 - 258 | 80 | 15 |
| LAU-61 | 458 - 711 | 155 | 29 |
| LAU-10 | 555 - 696 | 142 | 26 |
| SUU-11 | 325 | 245 | 7 |
| GPU-2/A | 586 | 417 | 20 |
| SUU-25 | 490 | 260 | 8 |
| CBU-55 | 519 | - | 13 |
| AIM-9 | 310 | 114 | 16 |
| 150 gal tank | 1155 | 135 | 14 |
| 230 gal tank | 1774 | 246 | 12 |
| Two 100 gal tanks | 1538 | 232 | 27 |

Drag is an index: the higher it is, the slower the aircraft. It grows when the station next to it is occupied, and the two wing pylons add 15. The weights are those in the manuals: for weapons DCS already has, the game uses its own, slightly different ones. Maximum takeoff weight is 14,444 pounds: check the total on the rearming screen before you go.

### Store limits

The mod does not enforce them: that is up to you. Speeds are in knots indicated and are maximums unless stated.

| Store | Carriage | Launch or release | g at launch | Dive | Emergency |
|---|---|---|---|---|---|
| Mk 81 | 350 | 300 | 0.7 - 1 | 45° | 300 |
| Mk 82 | 350 | 350 | 0.7 - 1 | 45° | 350 |
| CBU-55 | 350 | 300 | 0.5 - 4 | 60° | 300 |
| Rockets, sponsons | 350 | 325 | 0.7 - 4 | 45° | 150 |
| Rockets, wings | 350 | **at least 200**, 350 | 0.7 - 1 | 45° | 150, full 200 |
| SUU-11 | 350 | 350 | 0.5 - 4 | 70° | 150 |
| GPU-2/A | 350 | 350 | 0.5 - 4 | 60° | 250 |
| SUU-25 | 350 | 250 | 1 | 10° | 200 |
| AIM-9 | - | - | 1 - 1.5 | - | never |
| Tanks | 350 | - | - | - | 150 |

- The last column is emergency jettison: always in level flight, at 1 g. For tanks it applies to `DROP` as well.
- With stores on, stay between 0 and 4.5 g; with the SUU-11, between 0.5 and 4.5; with the two wing tanks, between 1 and 4.5. Above 13,142 pounds the aircraft's own limit applies, and it goes down.

## The weapon panels

![The weapon controls, on top of the instrument panel: the left side above, the right side below. Everything is safe.](../img/08_pannelli.jpg){.larga}

| N. | Control | What it does |
|---|---|---|
| 1 | `MSTR ARM` | Master arming switch. |
| 2 | `PWR` | Turns on the AN/ALE-39 countermeasures. |
| 3 | `INITIATE` | Releases chaff and flares. |
| 4 | `FLR CMD` | FLIR control from the pilot's seat. |
| 5 | `LASER ENABLE` | Pilot's consent for the laser. |
| 6 | `INTL GUNS` | Left and right machine guns. |
| 7 | `BOMB ARM` | Bomb fuzing. |
| 8 | `WPN STA MODE SELECT` | One switch per station: `FIRE`, `SAFE`, `DROP`. |

The red button at the far left is `STORES EMER REL`. The `EMER ST JETT` handle is on the pedestal.

### The chain of conditions

![Everything needed before a weapon will go.](../img/08_consensi_en.svg){.larga}

### Which switch for which weapon

![The right position of every switch. Station 1 is shown as the example.](../img/08_levette_en.jpg){.larga}

### The button on the stick

| Control | Key |
|---|---|
| Trigger, machine guns | `Space` |
| Weapons button | `RAlt + Space` |
| `MSTR ARM` | `M` |
| `INTL GUNS`, both | `LAlt + M` |
| `BOMB ARM`, one step | `B` |
| Next station | `N` |
| Mode of the chosen station | `LShift + N` |

Each press of `LShift + N` moves the station through `SAFE`, `DROP`, `FIRE`, and a message tells you where it is. The mouse is quicker: click the station's switch.

![The stick grip. The lower red button is the weapons button; the one at upper right is nosewheel steering.](../img/08_impugnatura.jpg){.piccola}

## The gunsight

![The reticle in the glass, in flight. 1: centre dot, 2 mils. 2: inner ring, 25 mil radius. 3: outer ring, 50 mil radius.](../img/08_mirino.jpg){.piccola}

The sight is a glass with a reticle projected on it. It computes nothing: it does not know the range, the wind or the weapon. You supply the numbers.

**To measure by eye:** 1 mil is 1 foot at 1000 feet. A 25-foot truck at 1000 feet fills the radius of the inner ring.

| Control | What it does | Keys |
|---|---|---|
| Brightness | Turns the reticle on and adjusts it. At zero it is off. | `RAlt + I` up, `RCtrl + I` down |
| `MIL DEPRESSION` | Lowers the reticle, from 0 to 270 mils. The ring reads tens: 5 means 50 mils. | `RAlt + O` +5 mils, `RCtrl + O` -5 mils |
| `FILAMENT` | Does nothing in this mod. | |

In a cold aircraft the reticle is off: turn up the brightness. It needs a generator on line. It is amber, but against a daytime sky it looks almost white. Beyond 40 mils the dot leaves the glass: raise the seat, as explained below.

### How far to lower the reticle

Bullets, rockets and above all bombs fall below the aircraft's axis. That is why the reticle can be lowered: turn `MIL DEPRESSION` until the dot shows where the round really lands.

![Left, the geometry. Right, the dot climbing to the target.](../img/08_mil_en.svg){.larga}

The figures apply to the mod: an 11,500 lb aircraft, flaps up, no wind, wings level. Speeds are read on the airspeed indicator, altitudes are above the target.

| Weapon | Dive | Speed | Firing altitude | `MIL DEPRESSION` |
|---|---|---|---|---|
| M60C, SUU-11, GPU-2/A | 10° | 200 knots | 500 ft | **10** |
| | 20° | 220 knots | 1000 ft | **10** |
| | 30° | 240 knots | 1500 ft | **10** |
| | 30° | 240 knots | 2000 ft | **15** |
| 2.75" rockets, M151 and M156 | 10° | 200 knots | 1000 ft | **40** |
| | 20° | 220 knots | 2000 ft | **35** |
| | 30° | 240 knots | 2500 ft | **25** |
| | 45° | 250 knots | 4000 ft | **15** |
| Zuni | 10° | 200 knots | 1000 ft | **35** |
| | 20° | 220 knots | 2000 ft | **30** |
| | 30° | 240 knots | 2500 ft | **20** |
| | 45° | 250 knots | 4000 ft | **15** |
| Mk 81, Mk 82 | 30° | 240 knots | 3500 ft | **265** |
| | 45° | 250 knots | 4500 ft | **185** |

In level flight bombs fall too far below: the sight stops at 270 mils and the nose hides the target. There you aim with the FLIR.

| Weapon | Attack | Speed | Release altitude | FLIR depression |
|---|---|---|---|---|
| Mk 81, Mk 82 | level | 200 knots | 1500 ft | 450 mils, 26° |
| Mk 81, Mk 82 | level | 200 knots | 2000 ft | 505 mils, 29° |
| CBU-55 | level | 180 knots | 1000 ft | 440 mils, 25° |
| CBU-55 | level | 180 knots | 1500 ft | 520 mils, 30° |
| CBU-55 | level | 180 knots | 2000 ft | 580 mils, 33° |

SUU-25 flares and AIM-9s have no setting: you release the first over the area and aim the second by the tone.

> **NOTE**
> These are our own figures. We calculated them from the way the weapons fall in DCS and checked them in flight with 21 bombs and 92 rockets. Bombs land within a few mils of the dot; rockets scatter 5-8 mils around it. For the guns the figure is calculated: at 20° and 850 metres the rounds landed 3 to 6 mils above the dot, most of all with the GPU-2/A. The real tables are in Volume II of the tactical manual, which we do not have.

**If you are off the planned numbers**, correct like this:

| If at release you... | Mk 81 and Mk 82, 30° | Mk 81 and Mk 82, 45° | Rockets, 30° |
|---|---|---|---|
| are 10 knots faster | 15 mils less | 10 less | 2 less |
| dive 5° shallower | 35 more | 30 more | 4 more |
| are 500 ft higher | 20 more | 10 more | 2 more |
| weigh 2000 lb more | 5 more | 5 more | 2 more |

With bombs everything matters; with rockets and guns hardly anything does: there, holding the dot still is what counts.

### Raise the seat

With the seat low the dot leaves the glass beyond 40 mils. For rockets and guns it is fine as it is; for bombs it is not.

1. Set the mils before you roll in.
2. Hold `SEAT ADJUST` at `UP` with the mouse and watch the glass.
3. Let go as soon as the dot appears **low** in the glass.

Go no higher: further up the frame hides the target while the dot closes on it. `RShift + Back` puts the seat back where it was.

## How to attack

![Four attacks. Altitudes are above the ground.](../img/08_profili_en.svg){.larga}

| Phase | What you do |
|---|---|
| 1 | Set every switch before you roll in. `MSTR ARM` last. |
| 2 | Wings level, ball centred, steady angle. The dot moves up toward the target. |
| 3 | Fire or release at the altitude you planned, no lower. |
| 4 | Pull up and turn away to the side: do not fly over your own explosions. |

### Which attack for which weapon

Angles and firing altitudes above the ground, from the tactical manual. Release speed is 220-250 knots, 240 being the best.

| Attack | Firing altitude, ft | Weapons |
|---|---|---|
| Level | 200-2500 | CBU-55, rockets. Flares up to 3000. |
| 10° dive | 400-600 | Guns, CBUs. Rockets from 1000. |
| 20° dive | 1000-1500 | Guns |
| | 2000-2500 | Rockets, CBUs |
| 30° dive | 2000-3500 | Rockets and machine guns. The 20 mm gun at 1500-2500. |
| 45° dive | 4000-5000 | Low-drag bombs, rockets, 20 mm gun |

The mod's Mk 81s and Mk 82s are the low-drag kind. The manual lists them only at 45°. Using them at 30° and in level flight is our choice, above the minimum altitudes in the table further on.

### The dive, step by step

The example is a Mk 82 at 30°, 3500 feet, 265 mils.

1. **Prepare.** Switches, mils, seat. Add the target's elevation to the release altitude: that is the number to read on the altimeter.
2. **Roll in slow and high.** 150 knots, 2700 feet above the release altitude, with the target 45 to 90 degrees to one side. Turn, drop the nose and bring the throttles to idle.
3. **Hold the nose** 29-30° below the horizon. Wings level and ball centred. The Bronco gains 5 knots a second: in 18 seconds it reaches 240. For 45° start 3200 feet above the release altitude, for 20° 2000.
4. **Let the dot climb.** At first it is short, below the target. Do not pull it up: it gets there on its own.
5. **Release** when the dot touches the target. If that happens at the planned altitude and speed, you hit. If it is not there yet at that altitude, do not chase it down: pull up and go round again.
6. **Pull up** at 2 or 3 g. Throttles forward when the nose passes the horizon, and do not drop below 170 knots.

We tried it in DCS with the test autopilot, with these very numbers: the bomb landed 7 metres from the target.

![The moment of release in DCS: 265 mils, 30°, the dot is on the trucks.](../img/08_bersaglio.jpg){.piccola}

**How to tell whether it will arrive at the right moment.** The dot must be below the target by a fraction of the mils you set:

| Altitude | How far below | Mk 82, 265 mils |
|---|---|---|
| 1.5 times the release altitude | a little over one third | at 5200 ft, about 100 mils |
| 1.25 times | one quarter | at 4400 ft, about 65 mils. The top cross, at the top of the outer circle, reaches the target at about 4150 ft |
| release altitude | nothing | at 3500 ft, on the target |

This holds with the nose steady at 29-30°: if you are steeper, the dot sits lower. If at 1.5 times it is already closer, it will arrive early: lower the nose a little, or break off and go round again.

### Strafing

- The dot must be steady on the target **before** you press, and until the last round. Start with it 10 or 20 mils below and let it climb.
- After the turn you need 3-5 seconds to aim. The dot reaches the target just before the firing altitude: then a burst of 1.5 seconds.
- Against a column of vehicles start from far out, in bursts, and correct by watching where they land.
- Release the trigger and break away to the side, not over the target.

### Rockets

- They feel the way you fly: ball centred and stick still while they leave.
- The first one tells you how far off you are. Correct with the second.

### Bombs in level flight, with the FLIR

The manual describes exactly this: the sensor in `FWD` acts as the sight. It works at night too.

1. **Before the attack** set `FLR CMD` to `OPERATOR` and the sensor to `FWD`. Tap `RAlt + .` until you have the degrees in the table, 1° at a time; `RAlt + ;` goes back. You read them on the triangle at the left of the screen. In the rear seat, `MILS` gives them in mils.
2. Go to `CPTR TRK`, wide field, put the sensor on the target and fly straight at it.
3. The triangle moves down as you get closer. From 3 to 5 degrees before the value in the table go back to `FWD`: `RCtrl + F` twice.
4. Hold altitude, speed and wings level. The target is high on the screen and moves down to the centre.
5. Release when it passes the centre of the reticle.

At 1500 feet and 200 knots you have 2 or 3 seconds from the moment you go back to `FWD`: keep your finger ready. If the target is already below the centre, you are late: go round again.

### Coming in low: the pop-up

Use it when you cannot afford to be seen. The manual describes it like this:

1. Come in between 50 and 500 feet, heading 20 to 90 degrees to one side of the target.
2. At 1-1.5 miles pull up with military power and 2-4 g.
3. Near the top, between 500 and 2000 feet, roll over toward the target and come down at 5-20 degrees.
4. Fire at once: rockets or guns, with the mils already set. There is little time to aim, so do not forget the altimeter.

### Firing from far away: lofted rockets

You fire with the nose up to mark an area without getting close. The sight is no use: distance, angle and speed are what count.

- 2.75" rockets: 200 feet above target elevation, 180 knots, nose 12 degrees up. The manual says they reach about 3 miles.
- Zuni: 3 to 5 miles.
- In the game, fired from 1100 feet with the nose at 13 degrees, a 2.75" rocket landed 3.5 nautical miles away and a Zuni 7.9. The Zuni goes farther than the manual says: try it first.
- One second late or one degree off moves the impact by 100 metres.

### Wind and moving targets

**Wind** carries the bomb for as long as it falls. For every 10 knots:

| Weapon | Drift |
|---|---|
| Mk 82, 30° or 45° | 160 ft |
| CBU-55, level, 1000 ft | 135 ft |
| Rockets | 45 ft |

Move the dot by that much toward the side the wind comes from.

**A moving target** needs lead. The manual's rule for gunfire: multiply its speed in miles per hour by 1.5 at 10 degrees, by 4.5 at 20-30, by 7.5 at 45. The result is how many feet ahead to aim. A truck at 30 miles an hour, in a 30-degree dive: 135 feet.

> **WARNING**
> With bombs, do not go below the release altitude. DCS does not simulate fragments, but the blast still reaches you, and on the real aircraft the fragments would too.

**Friendly troops.** At 250 metres from a Mk 82, or 100 from 2.75" rockets, a soldier on the ground still has a one in ten chance of being put out of action. Getting down to one in a thousand takes 425 and 175 metres. The figures are the manual's: they include delivery error and apply when you attack parallel to the friendly line.

### How far the blasts reach in DCS

Distances from the point of burst, measured in the game on 29 December 2026 against rows of stationary targets in the open.

| Weapon | Troops killed out to | Trucks destroyed / damaged out to | Armour destroyed / damaged out to |
|---|---|---|---|
| Mk 82, 500 lb | 121 m | 21 / 120 m | 15 / 39 m |
| Mk 81, 250 lb | 81 m | 21 / 80 m | 15 / 39 m |
| CBU-55 | 108 m | 47 / 120 m | 50 / 54 m |
| Zuni, high explosive | 42 m | none / 50 m | none |
| M151 rocket | 26 m | none / 40 m | none |
| White phosphorus rockets | none | none | none |

The targets stand a few metres apart, so the true limit may be slightly further out. A direct hit does far more. White phosphorus rockets only make smoke, even at 3 metres: this is a DCS limit, the real ones burn.

## The M60C machine guns

There are four, two in each sponson, in 7.62 mm. Each has 500 rounds and fires 550 a minute: 54 seconds of fire in all.

```checklist
Machine guns
Reticle .. ON
MIL DEPRESSION .. 10, AT 30° 15
INTL GUNS LH and RH .. READY
MSTR ARM .. ON
Trigger (Space) .. HOLD
# Bursts of 1 or 2 seconds
INTL GUNS LH and RH .. SAFE
MSTR ARM .. OFF
```

> **NOTE**
> One side at `READY` is enough for all four to fire. This is a DCS limit: on the real aircraft each switch controls its own side.

The manual wants bursts of about 1.5 seconds, 5 seconds at most, and no more than 125 rounds: beyond that the barrel wears. In a 30-degree dive you fire within 3000 feet of the target. In the mod the barrels do not heat up and do not jam.

## Rockets

![The LAU-10s have already fired and stay on, empty; meanwhile the SUU-11 pods are firing.](../img/08_fronte.jpg)

| Launcher | Rockets | Warheads | First to last rocket |
|---|---|---|---|
| LAU-68 | 7 of 2.75" | M151 high explosive, M156 white phosphorus, M257 illumination | 0.2 s |
| LAU-61 | 19 of 2.75" | M151 high explosive | 0.7 s |
| LAU-10 | 4 Zuni, 5" | high explosive, white phosphorus | 0.3 s |

White phosphorus (WP) makes smoke and marks the target for other aircraft. That is the Bronco's job.

```checklist
Rockets
Reticle .. ON
MIL DEPRESSION .. 25 AT 30° (ZUNI 20)
Selected stations .. FIRE
MSTR ARM .. ON
Weapons button (RAlt + Space) .. PRESS
# Zuni: hold for more than half a second
Stations .. SAFE
MSTR ARM .. OFF
```

**One at a time or all together.** The launchers have two modes. In RIPPLE one press empties them; that is how they start (estimate). In SINGLE each press fires one rocket per station. You can change it **only on the ground**, with the command "Rocket launchers RIPPLE / SINGLE", which has no key: assign one yourself in the controls screen. Mission makers can also set it in the Mission Editor, with the `Rocket launchers set to SINGLE` checkbox: handy when you start in the air.

- The smoke of a Zuni WP lasts four and a half minutes.
- From the wings, fire at 200 knots or more. After 2.75" rockets pull up at once.
- In ripple, the manual allows up to four stations with 2.75" rockets, only one with Zunis.

> **TIP**
> One or two rockets are enough to mark a target. Choose SINGLE before you leave.

## The SUU-11 gun pods

Each pod holds a 7.62 mm rotary machine gun with 1500 rounds.

```checklist
SUU-11 gun pods
Reticle .. ON
MIL DEPRESSION .. 10, AT 30° 15
Stations with the pod .. FIRE
MSTR ARM .. ON
Weapons button (RAlt + Space) .. HOLD
Weapons button .. RELEASE TO STOP
Stations .. SAFE
MSTR ARM .. OFF
```

Remember: it fires with the weapons button, not the trigger.

## The GPU-2/A gun pod

The GPU-2/A is a pod with an M197 inside, a three-barrel 20 mm cannon, and 300 rounds. It has its own battery: the aircraft only sends the firing signal.

You use it like the SUU-11: station at `FIRE`, `MSTR ARM` at `ON`, weapons button held down. It fires 750 rounds a minute, enough for 24 seconds. The real one can reach 1500, but the manual allows that only on modified pods.

> **NOTE**
> To fire, keep `BOMB ARM` at `SAFE`. At `NOSE & TAIL` the gun is safe and does not fire. At `TAIL` the real one goes to 1500 rounds a minute; in the mod it stays at 750.

- It goes only on stations 2 and 4. When you load it, the stations next to it are emptied; if you then put another store there, the gun pod comes off.
- Limits in the manual: 350 knots, fire between 0.5 and 4 g, jettison up to 250 knots in level flight. The mod does not enforce them.
- Open fire within 2000 feet of the target: that is its effective range.

> **WARNING**
> The GPU-2/A drops only with the `EMER ST JETT` handle. With `DROP` and with `STORES EMER REL` it stays on.

## Bombs

```checklist
Mk 81, Mk 82 and CBU-55 bombs
Reticle .. ON
MIL DEPRESSION .. MK 81-82: 265 AT 30°, 185 AT 45°
SEAT ADJUST .. UP UNTIL YOU SEE THE DOT
# CBU-55 level: FLIR FWD, 25° at 1000 ft
BOMB ARM .. NOSE & TAIL
Selected stations .. DROP
MSTR ARM .. ON
Weapons button (RAlt + Space) .. PRESS
Stations .. SAFE
BOMB ARM .. SAFE
MSTR ARM .. OFF
```

One bomb falls from every station at `DROP`, 0.05 seconds apart (estimate; about 0.06 measured in DCS). The order is from the outside in: 1, 5, 2, 4, 3. With a CBU-55 on 2 or 4, station 3 goes before them. No bombs can be loaded under the wings: if you have tanks or launchers there at `DROP`, they fall first. The order is documented for the Mk 81 and the CBU-55; for the rest it is an estimate.

To drop just one, put just one station at `DROP`. The manual wants Mk 81s and Mk 82s released one or two at a time, CBU-55s one at a time.

| `BOMB ARM` | What happens |
|---|---|
| `NOSE & TAIL` | The bomb explodes. |
| `TAIL` | Mk 81s and Mk 82s fall but do not explode. The CBU-55 explodes. |
| `SAFE` | The bomb falls but does not explode. |

`TAIL` arms the tail fuze only, and our Mk 81s and Mk 82s have theirs in the nose. If you fit a tail fuze by hand, in this mod `TAIL` still does not arm it: always use `NOSE & TAIL`.

The CBU-55 is a fuel-air bomb: it opens 1 second after release (estimate) and frees three smaller bombs on parachutes. Deliver it in level flight. DCS has no fuel-air effect: each bomb is an ordinary explosion equivalent to 65 kg (estimate).

### Altitude and fuze

The bomb arms while it falls. Released too low, it reaches the ground and does not explode.

- **Ready-made loadouts 10 and 11**: M904E4 fuze at 8 seconds (estimate: it is the Marines' setting; we have not found the Venezuelan and Philippine one). In level flight the bomb arms after about 1015 feet of fall.
- **Bomb loaded by hand**: DCS sets 4 seconds, about 260 feet. Change it to 8 on the rearming screen: the manual allows 4 seconds only for retarded bombs, and ours are all low-drag.
- **CBU-55**: on the real aircraft it needs at least 3.2 seconds of fall, 1 to open and 2.2 to arm the three bombs.

The manual's minimum altitudes for the Mk 82 with the fuze at 8 seconds:

| Attack | At 200 knots true, ft | At 250 knots true, ft |
|---|---|---|
| Level | 1400 | 1229 |
| 10° dive | 1900 | 1861 |
| 20° dive | 2230 | 2473 |
| 30° dive | 2690 | 3047 |
| 45° dive | 3293 | 3798 |

They are feet above sea level for a target at zero elevation: add the target's elevation. They assume a 2 g pull-up from level flight and 3 g from the dive. The 1400 and the 1900 are not there to arm the bomb but to stay clear of the fragments: that is why you need more altitude at 200 knots than at 250.

## The AIM-9s

![An AIM-9 has just left: only the rail remains under the left wing.](../img/08_missile_partito.jpg)

They are there to defend you against a helicopter or a slow aircraft that ends up in front of you.

```checklist
AIM-9
Wing station .. FIRE
MSTR ARM .. ON
# You now hear the seeker
Target .. AHEAD OF THE NOSE
Tone .. CHANGES WHEN LOCKED
Weapons button (RAlt + Space) .. PRESS
Wing station .. SAFE
MSTR ARM .. OFF
```

- Each press launches one missile only, the left one first. Tests in DCS confirm it for the mod; for the real aircraft the order is an estimate.
- The missile leaves even without a lock. Wait for the tone.
- You hear the tone in the headset only with the gear up, `MSTR ARM` at `ON` and the wing station at `FIRE`. On the ICS panel the `MSL` knob must be pulled (it already is at start); turn it to set the volume.
- Seeker cooling is not simulated: on the real aircraft it goes on at least 1 minute before launch. The missile panel, with `SELECT`, `TONE VOL` and `COOLANT`, is missing too.
- An AIM-9 cannot be jettisoned, not even in an emergency.

## SUU-25 flares

Each dispenser carries eight LUU-2s: parachute flares that light the ground at night.

```checklist
SUU-25 flares
Altitude .. NOT ABOVE 3000 FT AGL
Stations with the SUU-25 .. FIRE
MSTR ARM .. ON
Weapons button (RAlt + Space) .. PRESS
# One flare per station at each press
Stations .. SAFE
MSTR ARM .. OFF
```

The flare must burn out at 1000 feet above the ground or lower: released higher, it burns far from what you want to see.

> **WARNING**
> If you put the station at `DROP`, the whole dispenser falls with the flares still inside.

## Fuel tanks

Fuel is transferred with the three `EXT FUEL TRANS` switches: `LAlt + 1` left, `LAlt + 2` centre, `LAlt + 3` right. The rest is in [Systems](04_systems.md).

```checklist
Dropping a tank
EXT FUEL TRANS .. OFF
Tank station .. DROP
MSTR ARM .. ON
Weapons button (RAlt + Space) .. PRESS
Station .. SAFE
MSTR ARM .. OFF
```

A launcher, full or empty, is dropped the same way. If you try to fire a store that does not shoot, a message tells you to use `DROP`.

## Emergency jettison

![What each of the two controls drops.](../img/08_emergenza_en.svg){.larga}

| | `STORES EMER REL` | `EMER ST JETT` |
|---|---|---|
| Where | Red button, top left of the instrument panel | Handle on the centre pedestal |
| `MSTR ARM` | not needed | not needed |
| Power | battery | none |
| On the ground | no | yes |
| What falls | The five fuselage stations and the wings. Not the AIM-9s and GPU-2/As. | Stations 1, 2, 4 and 5 |

> **WARNING**
> `EMER ST JETT` works in the parking area too. Do not try it out.

### Bombs armed or inert

With either control the bombs fall **armed** if all three of these are true:

- `MSTR ARM` at `ON`;
- gear up and one generator on line;
- `BOMB ARM` at `NOSE & TAIL`; for the CBU-55, `TAIL` is enough.

They leave one at a time, 0.05 seconds apart (estimate; about 0.06 in DCS). If one is missing they fall inert, all together: that is what happens when you pull the handle without power. All other stores always fall inert.

> **TIP**
> Only want to get lighter? `BOMB ARM` to `SAFE` first, then jettison.

> **WARNING**
> On the real aircraft even an inert bomb can explode on impact: it is jettisoned away from troops and above the minimum altitude. The mod does not simulate this.

If a sponson is hit, its stations stop answering electrical commands, `STORES EMER REL` included (estimate). The handle still works, and the bombs on that side fall inert.

## AN/ALE-39 countermeasures

The aircraft carries 30 chaff cartridges, against radar, and 30 flares, against infrared missiles. The even split is an estimate.

```checklist
Before entering the area
PWR .. ON
CHF .. S
FLR .. S
Counters .. READ 30 AND 30
```

| Control | Key |
|---|---|
| `PWR`, on / off | `LShift + Insert` |
| Release chaff | `Insert` |
| Release a flare | `Delete` |
| `SALVO FLARE`, start and stop, in flight only | `LShift + Delete` |

![What goes out, and when, with each program.](../img/08_ale39_en.svg){.larga}

- At `O` the channel is off.
- On `CHF`, mode `P` releases 8 cartridges and mode `S` one.
- The switch at `OFF` stops a program already running.
- The `JMR` channel does nothing and always reads 00.
- The programs are fixed (estimate): on the real aircraft the ground crew sets them.

In a cold aircraft everything starts off; in a running one you find the switch at `PWR` and both modes at `S`. There is an `INITIATE` switch in the rear seat too.

## The historical loadouts

![Twelve loadouts ready to use in the editor and on the rearming screen.](../img/08_carichi_en.svg){.larga}

The mod only has weapons that a Bronco really carried in service and that a D-model manual allows. Where the source does not name the station, the split is an estimate.

| No. | Loadout | Max fuel | Source |
|---|---|---|---|
| 1 | Zuni WP (1), 2.75" WP rockets (5), 150 gal, one AIM-9L | full | [A] |
| 2 | Zuni WP (1 and 5), 150 gal, two AIM-9Ms | 69 % | [A] |
| 3 | Zuni WP (1 and 5), illumination rockets (4), 150 gal, one AIM-9L | 71 % | [A] |
| 4 | 2.75" WP (1 and 5) and HE (2 and 4) rockets, 150 gal | full | [A] [B] |
| 5 | SUU-25 (1 and 5), 2.75" WP rockets (2 and 4) | full | [A] |
| 6 | Three tanks, for ferry flights | 94 % | [A] |
| 7 | 2.75" HE rockets, SUU-11, Zuni HE under the wings | full | [C] [D] |
| 8 | LAU-61, Zuni HE, SUU-11 | 62 % | [C] |
| 9 | Three CBU-55s, Zuni HE under the wings | 85 % | [C] |
| 10 | Mk 81, 2.75" HE rockets, 150 gal | full | [E] |
| 11 | Four Mk 82s, 2.75" HE rockets under the wings | full | [F] |
| 12 | Two GPU-2/As (2 and 4) | full | [G] |

The fuel column tells you how much internal fuel to load so as not to exceed 14,444 pounds, with full external tanks. A ready-made loadout cannot do it by itself: its name reminds you, for example `fuel max 69%`. In loadout 3 the source has the 230 gallon tank; the 150 is our choice, for weight.

![The load used in the DCS test: Zuni on stations 1 and 5, SUU-11 on 2 and 4, CBU-55 on the centreline, AIM-9s under the wings. It is a test load, not a historical one.](../img/08_carico_da_sotto.jpg){.piccola}

How sure we are that the weapon was used:

| Confidence | Weapons |
|---|---|
| High | M60C, Zuni HE, 2.75" rockets, SUU-11, AIM-9 (carried; no launch on record), tanks |
| Medium | Zuni WP, illumination rockets, LAU-61, CBU-55, Mk 81, Mk 82 |
| Medium to low | GPU-2/A |
| Low | SUU-25 |

## What is not simulated

- **Bomb fragments**: there is only the blast.
- **The fuel-air cloud** of the CBU-55.
- **AIM-9 cooling** and the missile panel.
- **Electric fuzes**: the DCS rearming screen offers them, but the OV-10 cannot use them. Leave the M904E4.
- **The tail fuze**: `TAIL` ignores the fuze you fitted.
- **Store limits** and barrel wear: they are up to you.

## What has been tested in DCS

| Tested | Result |
|---|---|
| With `MSTR ARM` at `OFF` | Nothing fires |
| Machine guns, about 2.5 seconds | 92 rounds gone |
| LAU-68 from sponsons and wings, Zuni from sponsons | Full ripple |
| SUU-11, GPU-2/A, CBU-55, Mk 81, Mk 82, centreline tank | They work as they should |
| Zuni, SUU-25, illumination and smoke rockets | Burst, light and smoke where they should be |
| Damage on the target | See the blast table |
| Two AIM-9s | Left first, then right |
| `STORES EMER REL` | Stations empty |
| Chaff and flares, one of each | Counters from 30 to 29 |

Releases: with two Mk 82s, both `STORES EMER REL` and `EMER ST JETT` drop them armed at `NOSE & TAIL` and inert at `SAFE`. One press releases every selected bomb, about 0.06 s apart, outer ones first. With the 8-second fuze, in level flight, a Mk 82 does not explode from 700 ft and does from 1300 ft. Even when inert, DCS does a little damage to anything close by.

Not yet tested: LAU-61; the 230 and 100 gallon tanks; single rockets, and the AIM-9 tone by ear; `INTL GUNS` with one side only, and `BOMB ARM` at `TAIL`; the AN/ALE-39 programs.

## Sources

- Weapon panels and controls: NAVAIR 01-OV10D-1, pp. 8-1 to 8-5.
- Station limits and weights: NAVAIR 01-OV10D-1, pp. 1-64 to 1-70 and foldout FO-5. For the wing pylons the manual gives 750 lb on p. 1-64 and 600 lb on p. 8-1: the figure shows 750.
- AN/ALE-39: NAVAIR 01-OV10D-1, pp. 7-16 to 7-20.
- Gunsight: NWP 55-6-OV10A/D Vol. I, p. 1-5.
- Mils: our own, calculated with DCS ballistics and checked in flight on 29 December 2026. Axis of the sight and of the FLIR, and bombs with the FLIR: NWP 55-6-OV10A/D Vol. I, pp. 12-9 to 12-11.
- Dives, altitudes, attack speeds, dot position, wind and moving targets: NWP 55-6-OV10A/D Vol. I, pp. 3-1 to 3-6. Pop-up: p. 3-9. Lofted rockets: p. 3-10. Flare altitude: p. 3-11. Machine gun bursts: pp. 3-8, 3-9 and 4-18.
- Store limits: NWP 55-6-OV10A/D Vol. I, pp. A-3 to A-8; for the SUU-11, no longer there in 1992, NAVAIR 01-OV10D-1, p. 1-69. Weight of the 230 gallon tank: p. A-9, from the OV-10A table. Distances from troops: p. 10-72.
- Bombs: release order from NAVAIR 01-OV10D-1, pp. 1-65 and 1-66; fuzes from NWP 55-6-OV10A/D Vol. I, pp. 4-28, 4-49, 4-54, 4-59, 4-72, 4-79 and 4-80; minimum altitudes for the Mk 82, p. 4-70; `BOMB ARM`, pp. 1-1 and 4-35; armed bombs in emergency jettison, p. 1-5; inert bombs that can still explode, pp. 4-28 and 4-44. The 1015 and 260 feet of fall are our own calculation.
- Zuni WP: p. 4-7. GPU-2/A range: p. 4-20. AIM-9 cooling: p. 1-7. Same volume.
- Launchers and firing intervals: NWP 55-6-OV10A/D Vol. I, pp. 4-12 to 4-16; machine guns, fig. 4-10.
- [A] dstorm.eu, OV-10 loadouts in Desert Storm.
- [B] ov10squadron.com, "Ghost Riders Bronco Revival"; Project CHECO, 1969; NWP 55-6-OV10A/D, appendix A.
- [C] blackpony.org, history of VAL-4.
- [D] laststandonzombieisland.com, "Black Ponies at 50", 2019.
- [E] fdra-aereo.blogspot.com, Venezuela 1992, 2013.
- [F] key.aero, the battle of Marawi.
- [G] OV-10 Bronco Association, VMO-2 in Vietnam from February 1970: read only in a search engine summary. Two pods per aircraft: estimate.
- GPU-2/A: stations, weights and jettison from NWP 55-6-OV10A/D Vol. I, appendix A; limits and rate of fire also from NAVAIR 01-OV10D-1, p. 1-69. Length and diameter from p. 4-20 of the same volume; safety and rate of fire with `BOMB ARM` from p. 1-1.
