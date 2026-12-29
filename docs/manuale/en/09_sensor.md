# The sensor

![The FLIR screen in the middle of the instrument panel, in front of the pilot.](../img/09_apertura.jpg){.larga}

> **AT A GLANCE**
> - The AN/AAS-37 FLIR sits in the turret under the nose: it sees heat, by day and by night.
> - The observer runs it. The pilot can turn it on, or take it over, with `FLR CMD`.
> - From switched off it needs 8 minutes to cool down. Turn it on right after engine start.
> - `CPTR TRK` and `Enter`: the sensor stays fixed on a point on the ground.
> - The laser only measures range. **It does not designate targets for any weapon.**

## What it is and who runs it

![The observer's seat: the screen on the left, the FLIR panel beside it, the LASER panel below.](../img/09_posto_osservatore.jpg){.larga}

The same picture goes to two screens: the observer's large one and the pilot's small one. The full set of controls is in the back.

**If you fly alone** you can move to the back with `2` and return to the front with `1`. Or stay in front: the sensor keys work from either seat.

## The panels

The numbers in the table are those in the figure that follows.

| N. | Control | What it does |
|---|---|---|
| 1 | `MODE` | Sensor mode. |
| 2 | `ELEVATION` | Elevation, in `POS` only. |
| 3 | `AZIMUTH` | Azimuth, in `POS` only. |
| 4 | Status lights | `SYS GO` lights at the end of the test. |
| 5 | `BIT ON` | Built-in test. |
| 6 | `FOV` | Wide or narrow field. |
| 7 | `POL` | White hot or black hot. |
| 8 | `FOCUS` | Focus: matters in `NAR` only. |
| 9 | `LASER` | Observer's arming switch: `ARM`, `OFF`. |
| 10 | `LASER RANGE` | The range, in metres. |

The screen has controls of its own: `PWR`, `BRIGHTNESS` and `CONTRAST` in the back, `BRT` and `CTRS` in the front. `PWR` turns off the observer's screen only.

![The observer's two panels, with the sensor just turned on: `NOT READY` and `COOLING` are amber.](../img/09_pannelli.jpg)

## Turning it on

![What happens after you turn it on.](../img/09_tempi_en.svg){.larga}

```checklist
FLIR, turn-on
Generators .. ON LINE
NO.3 INV circuit breaker .. IN
MODE .. STBY
FLR CMD (pilot) .. OPERATOR
Screen PWR .. ON
NOT READY .. OUT AFTER 100 S
COOLING .. OUT AFTER 8 MIN
BIT ON .. PRESS
SYS GO .. LIT AFTER 40 S
SYS GO .. PRESS TO CLEAR
MODE .. CPTR TRK
```

- The BIT is optional. The button does nothing while `NOT READY` and `COOLING` are lit, nor while the pilot has control.
- If you start in the air or with engines running, the sensor is already cold, in `STBY`.
- At `STBY` there is no picture. The front screen says `SENSOR ON STANDBY` and how to turn it on.
- If you go to `CPTR TRK` before the 8 minutes are up the green symbols appear, but the picture does not: that is not a fault. The picture starts to emerge from black after 7 min 12 s (estimate) and is complete at 8 minutes. `NOT TIMED OUT` shows the minutes and seconds left.
- If you turn it off, the sensor warms up. After 5 minutes (estimate) you start all over again.

> **TIP**
> When you do not need it, leave it in `STBY`, not `OFF`: the lens is protected and the sensor stays cold.

## The modes

![The `MODE` knob in the five modes besides `OFF`.](../img/09_modi.jpg){.larga}

| N. | Mode | What the sensor does | Use it for |
|---|---|---|---|
| 1 | `STBY` | Rests with the lens protected: 200° left, 15° up. It stays cold. | Taxi, takeoff, landing and waiting. |
| 2 | `MAN TRK` | You move it, fixed to the aircraft: if you turn, the picture slides. | Searching in straight flight. |
| 3 | `CPTR TRK` | You move it, fixed to the ground: if you turn, the point stays there. | Almost everything: watching a point while the aircraft turns. |
| 4 | `POS` | Goes where the `AZIMUTH` and `ELEVATION` knobs point. | Looking in a set direction, for example 90° right. |
| 5 | `FWD` | Looks straight ahead, 0 to 57° down. | Looking ahead at night, and aiming bombs in level flight: see chapter 8. Read the depression in `MILS`. |

`RCtrl + F` steps to the next mode, `RCtrl + RShift + F` goes back.

## Where it looks

![The turret's limits.](../img/09_torretta_en.svg){.larga}

| | Wide field, `WIDE` | Narrow field, `NAR` |
|---|---|---|
| How much it sees | 20° (estimate) | 6.7° (estimate) |
| Speed with the keys | 20° per second (estimate) | 5° per second (estimate) |
| Focus | not needed | `FOCUS`: usually at infinity |

The `TRACKING SENSITIVITY` knob slows the movement: the higher the number, the slower the sensor. Use it in the narrow field.

## What you see

![The pilot's screen in DCS. On the right, in a test without the picture, the sensor is searching and `GRAY SCALE` is on.](../img/09_schermo.jpg){.larga}

| N. | Mark | What it tells you |
|---|---|---|
| 1 | Triangle at the top | Turret azimuth: here straight ahead. |
| 2 | Triangle on the left | Elevation: here 30° below the aircraft's own axis, not below the horizon. |
| 3 | Reticle | Where the sensor points. |
| 4 | Box | `MAN TRK` or `CPTR TRK`: ready to lock. |
| 5 | Gray scale | Only for adjusting the screen. |

At the bottom right you read the mode: `STBY`, `MAN TRK`, `CPTR TRK`, `POS`, `FWD`, or `PILOT` when the pilot has control. This is our own help, like the cooling time: the real set does not write them. Read the range on the `LASER RANGE` panel.

![White hot on the left, black hot on the right: the same countryside with the tones swapped.](../img/09_polarita.jpg){.larga}

- `POL` swaps the tones: at `WHT HOT` heat is bright, at `BLK HOT` it is dark. Try both.
- `GAIN` adjusts the contrast: the higher it is, the more heat stands out from cold.
- `LEVEL` adjusts the brightness of the picture only, not of the symbols. At night, if the screen dazzles, turn it down: vehicles stand out better.
- `BRIGHTNESS` and `BRT` adjust the whole screen, symbols included. If the mission starts between 19 and 7 hours they are already turned down.
- `CONTRAST` and `CTRS` lighten or darken the picture only.
- `RTCL BRT` adjusts the brightness of the reticle only.
- `GRAY SCALE` shows the gray strip: adjust the screen until you can tell all the steps apart, then turn it off.

## Locking a point

![Left, the four dots: locked. Right, the box: the sensor is still searching.](../img/09_aggancio.jpg){.larga}

```checklist
Locking
MODE .. CPTR TRK
FOV .. WIDE
Reticle .. ON TARGET
FOV .. NAR
Reticle .. CORRECT
Enter .. PRESS
Box .. TURNS INTO FOUR DOTS
# Enter again to break lock
```

`Enter` locks only if the reticle is on the ground and `FLR CMD` is at `OPERATOR`. The lock holds with the aircraft banked too: tested in DCS up to about 20° of bank. You lose it if:

- the turret reaches its stops;
- you change `MODE`;
- the pilot takes control;
- power is lost, or the turret fails.

> **NOTE**
> The mod locks a point on the ground, not an object. A parked truck stays in the reticle; if it drives off, it leaves it. Follow it with the keys in `CPTR TRK`.

## When the pilot takes over

| `FLR CMD` | What happens |
|---|---|
| `OPERATOR` | The observer has control. This is the normal position. |
| `WIDE` | The pilot has control: turret straight ahead, wide field. |
| `NARROW` | The pilot has control: turret straight ahead, narrow field. |

The key is `RCtrl + P`. When the pilot takes control the lock breaks, the rear controls stop responding and `PILOT CONTROL` lights up for the observer.

> **NOTE**
> The centre of the screen is not where your rounds go. To aim, use the [gunsight](08_weapons.md#the-gunsight).

## The laser

> **WARNING**
> The laser in this mod **only measures range**. It does not designate for laser-guided bombs or missiles, yours or anyone else's. The code on the `LRD CODE GENERATOR` panel can be changed, but nothing reads it.

![The conditions for the laser to fire.](../img/09_laser_catena_en.svg){.larga}

```checklist
Measuring a range
LASER ENABLE (pilot) .. ON
LASER (observer) .. ARM
Reticle .. ON TARGET
LRD INHIB .. OUT
LASER button (RAlt + L) .. HOLD
LASING .. LIT
LASER RANGE .. READ METRES
LASER button .. RELEASE
LASER .. OFF
```

- The range is in metres, four digits: 9999 at most.
- When you release the button, the last number stays on until you measure again or put `LASER` at `OFF`. If `LASING` is out, you are reading an old value.
- The sensor must look down: toward the horizon, or too far away, you read 0000.
- `FOV` at `NAR` helps you aim, but is not required.

![The directions in which the laser is blocked.](../img/09_laser_zone_en.svg){.larga}

The maximum altitude, 15,000 feet, is barometric, not height above the ground.

### The laser test

The `LRD CODE GENERATOR` panel has a `TST` button. During the test the laser really fires: you need every condition above, gear up included.

1. `TST` - press: `ON` lights up.
2. `LASER` button - hold for 20 seconds.
3. Read 9985 in `LASER RANGE`, then `GO` lit.
4. `TST` - press again: `OFF` lights up. While it is at `ON` the laser does not measure real ranges.

## If it does not work

| What you see | What it means |
|---|---|
| Black screen, no symbols | `PWR` off, `MODE` at `OFF`, or no power. |
| `SENSOR ON STANDBY` | `MODE` is at `STBY`: choose another mode, or set `FLR CMD` to `WIDE` or `NARROW`. |
| `FLIR OFF: CARGO DOOR REMOVED` | The cargo door has been removed: refit it on the ground. See [chapter 11](11_cargo.md#dropping-paratroopers). |
| Symbols but no picture, `NOT TIMED OUT` | The sensor is cooling: wait for the time written below it. |
| The rear controls do not respond | `PILOT CONTROL` lit: the pilot must go back to `OPERATOR`. |
| `Enter` does not lock | You need `MAN TRK` or `CPTR TRK`, a cold sensor, `FLR CMD` at `OPERATOR` and the reticle on the ground. |
| `LRD INHIB` lit | You are pointing into a no-fire zone: turn the aircraft or the sensor. |
| `NOT READY`, `RCVR CONV FAIL` and `LRD FAIL` together | Turret failure: no picture and no laser. |
| Everything goes off at once | No generator, inverter 3 has failed, or its breaker is pulled. |
| The point runs away in `CPTR TRK` | You are over sloping ground, or the attitude gyro has failed. |

## What the mod does not do

- The laser does not designate for weapons.
- The lock does not follow moving objects.
- Range and the fixed ground point are worked out over flat ground, at the height of the terrain below the aircraft. In the mountains the range is wrong and the point drifts.
- `OFFSET COMD`, `INITIAL GATE SIZE` and `BIT ABA` are only drawn.
- The `RCVR O TEMP`, `CONTROL SERVO FAIL`, `POWER SUPPLY FAIL`, `CODE FAIL`, `RANGE FAIL` and `LOW POWER` lights come on only in the light test.
- The picture is what DCS draws from the turret: how hot an object looks is up to the game.

> **NOTE**
> The picture comes from a separate file, `OV10_AV.dll`. To do without it, write `FLIR_DLL = false` in `entry.lua`: the symbols remain. Do not simply delete the file, or DCS will no longer let you fly the aircraft.

## The keys

| Key | What it does |
|---|---|
| `RCtrl + F` / `RCtrl + RShift + F` | Next / previous mode |
| `RCtrl + C` | Straight to `CPTR TRK`, with `FLR CMD` at `OPERATOR` |
| `;` `.` `,` `/` | Slew up, down, left, right |
| `Enter` | Lock and break lock |
| `RCtrl + V` | Wide or narrow field |
| `RCtrl + RShift + V` | White hot or black hot |
| `RAlt + ;` / `RAlt + .` | Less / more depression, in `FWD` |
| `RCtrl + P` | Pilot's `FLR CMD` |
| `RCtrl + L` | Pilot's `LASER ENABLE` |
| `RCtrl + RShift + L` | Observer's `LASER`, `OFF` / `ARM` |
| `RAlt + L` | Laser, for as long as you hold it |

> **TIP**
> On an Italian keyboard the four slew keys fall in awkward places. Assign the two sensor axes to a mini-stick: the movement is smoother too. All the commands are in [Controls](12_controls.md).

## What has been tested in DCS

| Tested | Not yet tested |
|---|---|
| Picture on both screens | Laser and range on a real target |
| White hot and black hot, narrow field | Analogue axes |
| Lock holding with the aircraft banked | Locking on mountains |
| BIT through to `SYS GO` | Warming up and cooling down again |

## Sources

- Sensor, modes, times and turret limits: NAVAIR 01-OV10D-1, pp. 8-7 to 8-19. The manual gives 2 and 10 minutes as the longest times for `NOT READY` and `COOLING`: the mod uses shorter values, within those limits.
- Laser no-fire zones: NAVAIR 01-OV10D-1, fig. 8-12.
- Pilot's control: NAVAIR 01-OV10D-1, p. 8-7 and fig. 8-8.
