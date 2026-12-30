# Radio and navigation

![The UHF radio is on the left half of the instrument panel; the BDHI is the round dial with needles, bottom centre.](../img/07_apertura.jpg){.larga}

> **AT A GLANCE**
> - You talk on the AN/ARC-51 UHF radio: 225.00 - 399.95 MHz in 0.05 steps.
> - The radio works when the right-hand knob is at `T/R` and the frequency is correct.
> - Press `RAlt + \` for the radio menu. The tower is under F5, the ground crew under F8.
> - You also have two VHF-FM radios and one HF: the intercom panel chooses the one you talk on.
> - With SRS the radios and the IFF come across by themselves, no files to copy.
> - TACAN tells you where a station is and how far away. Read it on the BDHI, on the double needle.
> - From a cold aircraft TACAN needs 90 seconds for bearing and 180 for distance.
> - With the radio at `ADF`, the single needle on the BDHI points to whoever is transmitting on your frequency.

## The UHF radio

![The radio panel as you find it in a running aircraft: `T/R`, `MAN`, 305.00, channel 1.](../img/07_uhf.jpg){.larga}

The radio is on the instrument panel, in front of the pilot. With the engines off, battery power is enough: on the ground the landing gear handle is down, so the `SECONDARY` bus is live. Use in a cold aircraft has not been tested in DCS yet. The buses are explained in [Systems](04_systems.md).

| N. | Control | Positions | What it does |
|---|---|---|---|
| 1 | Function | `OFF` / `T/R` / `T/R+G` / `ADF` | At `OFF` the radio is silent. At the other three you receive and transmit. At `ADF`, BDHI needle 1 also [points to the station](#adf-the-single-needle). |
| 2 | Mode | `PRESET CHAN` / `MAN` / `GD XMIT` | Chooses what sets the frequency: the channel, the three knobs, or guard, 243.00. |
| 3 | `PRESET CHAN` | 1 - 20 | Picks a stored channel. Only used with the mode knob at `PRESET CHAN`. |
| 4, 5, 6 | Three lower knobs | tens, units, decimals | Dial the frequency. Only used with the mode knob at `MAN`. |
| 7 | `VOL` | 0 to 100% | Volume. Set halfway at mission start. |
| 8 | `SQ DISABLE` | `OFF` / `ON` | `ON` removes squelch: you hear the hiss and the weak signals. |
| 9 | `MC` window | 225.00 - 399.95 | Only the frequency dialled with the three knobs, in steps of 0.05 MHz. |
| 10 | Channel window | 1 - 20 | The channel picked with `PRESET CHAN`. |

> **NOTE**
> The knobs go down to 220.00, but below 225.00 the radio does not work. If it seems dead, check the digits first.

### Dialling a frequency

```checklist
UHF radio, manual frequency
Function .. T/R
Mode .. MAN
Tens of MHz .. AS REQUIRED
MHz units .. AS REQUIRED
Decimals .. AS REQUIRED
Window .. READ BACK FREQUENCY
VOL .. AS DESIRED
# Krymsk tower, in the DCS test: 253.00
```

![The radio tuned to 253.00, during the DCS test.](../img/07_radio_nel_cruscotto.jpg)

### Using the channels

1. Mode - `PRESET CHAN`.
2. `PRESET CHAN` - the number you need; read it in the round window.

The `MC` window does **not** follow the channel: it keeps showing the frequency dialled by hand. The same goes for `GD XMIT`: the radio is on 243.00, but the digits do not change.

The mission sets the 20 channels, on the radio tab of the editor. If the mission leaves them alone, channel 1 is 251.00, channel 2 is 252.00 and so on up to channel 20, which is 270.00.

### What you find at mission start

| | Cold aircraft | Running or airborne |
|---|---|---|
| Function | `OFF` | `T/R` |
| Mode | `MAN` | `MAN` |
| Frequency | 305.00 | 305.00 |
| Channel | 1 | 1 |
| `SQ DISABLE` | `OFF` | `OFF` |

The aircraft frequency set in the mission editor does not reach the radio: you always start on 305.00. In your own missions use the channels.

## Talking to the tower and the ground crew

1. Dial the tower frequency.
2. Press `RAlt + \`: the radio menu opens.
3. F5 for the tower, F8 for the ground crew.
4. Pick your request and wait for the answer.

![Krymsk answers: heading, distance, pressure and runway.](../img/07_torre_risponde.jpg){.larga}

The DCS key `\`, on its own, works on the ground or with easy communications. In flight, with realistic ones, it opens nothing.

On the wrong frequency the tower does not answer. In our test an error of 0.05 MHz was enough: silence at 253.05, a reply at 253.00.

The ground crew also answered with the real radio in use and easy communications off.

> **NOTE**
> There is no tanker in the menu: the Bronco does not refuel in flight.

### With easy communications

If easy communications are on in the DCS options, the game does the tuning: pick the tower in the menu and the radio moves to the right frequency by itself.

- The digits on the panel do **not** follow: they keep showing what you dialled.
- As soon as you change frequency, channel or mode on the panel, the radio goes back to what the panel says.

### If the radio does not work

| What you see | What to check |
|---|---|
| Nobody answers | Function at `T/R`? Right mode? Frequency exact to the last digit? |
| You hear nothing | `VOL` turned up? Battery or generators on? |
| The digits are there, but the radio is silent | It has failed, or the frequency is below 225.00. |
| The digits are not the tower's, yet the tower answers | You are at `PRESET CHAN`, or easy communications are on. |

## Talking: the throttle microphone switch

On the real aircraft the microphone is a switch on the right power lever: up (`XMIT`) you talk on the radio, down (`ICS`) to the other seat. The radio that transmits is always the one chosen with the intercom knob. In DCS there are three commands, in the `Communications` category.

| Command | Keyboard | What it does |
|---|---|---|
| `Throttle MIC switch - XMIT (call radio menu)` | `RAlt + \` | Opens the DCS radio menu: tower, JTAC, wingmen. |
| `Throttle MIC switch - XMIT, push to talk (VOIP, SRS)` | `RCtrl + \` | Hold it to talk to other people on the chosen radio. |
| `Throttle MIC switch - ICS, push to talk (SRS)` | `RShift + \` | Hold it to talk on the SRS intercom. |

Assign the second one to a throttle button: that is your PTT. If the chosen radio is off, or the knob is at `INT`, DCS voice does not transmit.

> **NOTE**
> The same key drives both DCS voice and SRS. If you run them together you talk on both: turn one off. SRS follows the key when its profile has `Allow INCOCKPIT DCS Controlled PTT` on, which is the default.

## VHF-FM, HF and intercom

Besides the UHF you have two VHF-FM radios and one HF. The intercom panel chooses which one you talk on.

| Radio | Where | Frequencies, MHz | On at | On the intercom |
|---|---|---|---|---|
| UHF AN/ARC-51 | instrument panel | 225.00 - 399.95 | `T/R` | `UHF` |
| VHF-FM no. 1 AN/ARC-54 | left console, and rear seat | 30.00 - 75.95 | `PTT` | `VHF#1` |
| VHF-FM no. 2 AN/ARC-131 | right console | 30.00 - 75.95 | `T/R` | `VHF#2` |
| HF AN/ARC-120 | left console | 2.000 - 29.999 | `AM` | `HF` |

With the engines running they are already on; in a cold aircraft they are at `OFF`.

```checklist
Talking on another radio
Radio .. ON
Frequency .. SET
Intercom selector .. TO THAT RADIO
Knob for that radio .. PULLED
`RCtrl + \` .. HOLD AND TALK
# For the DCS radio menu use RAlt + \
```

### The intercom

![The C-6533 panel on the left console, as you find it with the engines running.](../img/07_interfono.jpg){.larga}

| N. | Control | What it does |
|---|---|---|
| 1 | Selector | The radio you talk on: `INT`, `UHF`, `VHF#1`, `HF`, `VHF#2`. Starts at `UHF`. |
| 2, 3, 4, 5 | `UHF`, `VHF#1`, `HF`, `VHF#2` | Pulled: you hear that radio. Turned: its volume. |
| 6 | `TCN` | The TACAN Morse identifier. |
| 7 | `MSL` | The AIM-9 tone. If the Sidewinder is silent, look here. |
| 8 | `VOL` | Master volume. |
| 9, 10, 11 | `INT`, `HM`, `HOT MIKE` | They talk to the other seat: they only work [with SRS](#srs). |
| 12 | `CALL` | You can press it, nothing more. |

- **Right-click** pulls the knob, **left-click** pushes it, the **mouse wheel** turns the volume.
- You always hear the radio chosen with the selector, even with its knob pushed in.
- Every radio has two volumes, its own and the intercom one: if you hear nothing, check both.
- At `INT` no radio transmits.

There are also two commands you can assign for the selector: `ICS transmit select: next` and `previous`.

### The two VHF-FM radios

![VHF-FM no. 1, left console. The observer has a copy of it in the lower row.](../img/07_fm1.jpg)

![VHF-FM no. 2, right console.](../img/07_fm2.jpg)

| No. 1 | No. 2 | Control | What it does |
|---|---|---|---|
| 1 | 1 | Mode | `OFF`; `PTT` or `T/R` to receive and transmit; `RETRAN`; `HOME`. |
| 2, 3 | 2, 3, 4, 5 | Frequency | Steps of 0.05 MHz. Starts at 30.00. |
| 4 | 6 | `VOL` | Volume. Set halfway at mission start. |
| 5 | 7 | Squelch | `CARR` is normal. `DIS` lets hiss and weak signals through. |

- **After every frequency change wait 5 seconds.** You hear a tone: while it lasts, the radio neither receives nor transmits.
- **`RETRAN`** acts as `T/R` in DCS. With SRS it really does retransmit.
- **`HOME`** does not guide you to the transmitter: DCS does not say where a signal comes from. On no. 2 it also removes the TACAN bearing, and the double needle stays still.
- No. 2 can be dialled above 75.95, but it is silent there.

**Who controls no. 1.** Each seat has a `VHF-FM TAKE CMD` switch; yours is on the right wall. Move it and you take control: the green light next to it shows who has it. If no. 1 does not follow your knobs, the rear seat has control.

### The HF radio

![The HF radio, left console, as it starts: `AM`, 3.900 MHz.](../img/07_hf.jpg)

| N. | Control | What it does |
|---|---|---|
| 1 | Mode | Use `AM`. `USB` and `LSB` sound and transmit as `AM`. `DATA` and `CW` are silent. |
| 2, 3, 4, 5 | Frequency | MHz, then hundreds, tens and units of kHz. |
| 6 | `RF SENS` | Works as the volume (estimate). |

The HF has no squelch: the background hiss stays. It needs more power than the others: with the generators stopped, or without inverter 2, it is silent.

> **NOTE**
> DCS towers transmit in AM: call them on UHF or HF. The VHF-FM radios are for talking to people, or to units the mission puts on FM.

## SRS

SRS, or SimpleRadio Standalone, is the external program many servers use for radio. The mod already works with it: there is nothing to copy.

1. Install SRS from its own site and follow its guide.
2. Start SRS and connect it to the server.
3. Get into the aircraft: the Bronco's radios appear by themselves, under their own names.
4. Talk with `RCtrl + \` or with the key you chose in SRS.

| In SRS | Bronco radio | Modulation |
|---|---|---|
| Intercom | AN/AIC-18 | intercom |
| 1 | UHF AN/ARC-51 | AM, with guard 243.00 |
| 2 | VHF-FM no. 1 AN/ARC-54 | FM |
| 3 | VHF-FM no. 2 AN/ARC-131 | FM |
| 4 | HF AN/ARC-120 | AM |

**The cockpit is in charge.** SRS takes frequency, power, volume and chosen radio from the panels. If a radio is off, or has no power, it is silent in SRS too.

With SRS, some controls that do nothing in DCS come alive:

| Control | With SRS |
|---|---|
| UHF `T/R+G` | You really do hear 243.00 as well. |
| `INT` and `HM` | Intercom volume: the louder of the two counts. |
| `HOT MIKE` pulled | Intercom always open, no key needed. Not with the selector at `INT`. |
| `RETRAN` on both FM radios | Each repeats the other. Needs at least 5 MHz between them and a server with `Retransmit Node Limit` at 1 or more. |
| IFF | Codes and `IDENT` reach SRS: see [IFF](#iff). |

- SRS has no sideband: `USB` and `LSB` go out as AM.
- SRS adds cockpit noise to your microphone: with the engines running, louder with a door open (estimate).
- The TACAN identifier and the missile tone stay in DCS.

> **WARNING**
> DCS voice and SRS listen to the same key. If both are on you talk on both: turn one off.

> **NOTE**
> The link has been checked with SRS 2.5.0.1, but outside DCS. It has not yet been tried online with other people. If you find a fault, tell us.

## IFF

The AN/APX-64 IFF answers radars that ask who you are. DCS has no such transponder: the panel works, but only SRS, and whoever reads it from there, sees your codes. The game's aircraft and radars take no notice.

![The IFF panel on the right console, as you find it with the engines running.](../img/07_iff.jpg)

| N. | Control | What it does |
|---|---|---|
| 1 | `MASTER` | `OFF`, `STBY`, `LOW`, `NORM`, `EMER`. It replies from `LOW` upward. `LOW` acts as `NORM`. |
| 2 | `CODE` | Mode 4: **A** or **B**. `ZERO` erases the codes, `HOLD` keeps them. |
| 3 | `MODE 4` | Mode 4 on, switch up, or off. |
| 4 | `AUDIO` / `OUT` / `LIGHT` | Mode 4 signalling: nobody interrogates here, so it stays silent. |
| 5, 6 | `REPLY`, `TEST` | Lights. Press them to test the lamp. |
| 7, 8, 9, 10 | `M-1`, `M-2`, `M-3/A`, `M-C` | `ON` replies, `OUT` does not, spring-loaded `TEST` runs the test. |
| 11 | `IDENT` / `OUT` / `MIC` | Makes you stand out for the controller. |
| 12 | `MODE 1` | Two digits: the first 0 to 7, the second 0 to 3. |
| 13 | `MODE 3/A` | Four digits, 0 to 7. Starts at 1200 (estimate). |
| 14 | `RAD TEST` / `MON` | Moves, nothing more. |

Knobs 1 and 2 turn with mouse clicks. The **mouse wheel** pulls them out or pushes them in.

```checklist
Replying to IFF
MASTER .. STBY
Warm-up .. 2 MIN
MODE 3/A .. YOUR CODE
M-3/A .. ON
MASTER .. NORM
# With engines running it is already warm and at NORM
```

### IDENT, EMER and test

- **`IDENT`:** hold the switch up for a moment. The identification lasts 30 seconds. With the switch at `MIC` it starts by itself when you talk on the radio with the `XMIT` key.
- **`EMER`:** pull the `MASTER` knob with the wheel, then turn it. It replies on every mode, even with the switches at `OUT`, and 3/A becomes 7700. If you do not pull it, it goes back to `NORM`. One command you can assign does it all: `IFF MASTER knob: pull and EMER / back to NORM`.
- **From the rear seat:** open the `EMERGENCY IFF` guard and select `ON`. It works even with `MASTER` at `STBY` (estimate). Closing the guard goes back to `NORMAL`.
- **Test:** with `MASTER` at `NORM`, hold one of the switches from `M-1` to `M-C` at `TEST`. After one second (estimate) `TEST` lights up. Mode 4 has no test.

### Mode 4

This is the encrypted mode. It needs `MODE 4` at `ON`, `CODE` at **A** or **B**, `MASTER` at `LOW` or above, and the codes still in memory.

> **WARNING**
> You lose the codes if you set `MASTER` to `OFF`, if power fails, or if you turn `CODE` to `ZERO`. They cannot be reloaded during the mission: the `IFF` light comes on and mode 4 is over.

To shut down on the ground without losing them:

1. `CODE` - one click to `HOLD`, parked and with power on. After 3 seconds it goes back to **A** by itself.
2. Wait another 15 seconds before removing power.
3. The codes stay until the next take-off.

`ZERO` needs the knob pulled, like `EMER`: that way you cannot get there by mistake.

### What is missing

- `REPLY` never lights by itself and there is no `AUDIO` tone: nobody really interrogates you.
- `M-C`, the altitude, can be switched on and tested, but SRS does not send it. The mode 2 code cannot be chosen: SRS receives 0.
- `IFF ANT SEL`, `RAD TEST` and `MON` move, nothing more.
- On the real aircraft the pilot's seat sets the IFF to emergency as it leaves. In the mod it does not.

## TACAN

![The TACAN panel, on the centre pedestal: channel 16, function `T/R`.](../img/07_tacan.jpg)

| N. | Control | What it does |
|---|---|---|
| 1 | Outer ring | The tens of the channel, 0 to 12. |
| 2 | Inner knob | The units, 0 to 9. |
| 3 | Function | `OFF`, `REC`, `T/R`, `A/A`. |
| 4 | `VOL` | Volume of the Morse ident. Set halfway at mission start. |
| 5 | Window | The channel. |

TACAN is a radio beacon: the ground station tells your aircraft which way it lies and how far off it is. Each station has a channel. At mission start you find channel 1: at `OFF` in a cold aircraft, at `T/R` in a running one.

```checklist
TACAN
TACAN PWR .. NORM
Function .. T/R
Channel, tens .. AS REQUIRED
Channel, units .. AS REQUIRED
VOL .. AS DESIRED
Morse ident .. LISTEN AND COMPARE
BDHI needle 2 .. STEADY
Distance .. UNCOVERED
# Cold aircraft: 90 s for bearing, 180 s for distance
```

| Function | What you get |
|---|---|
| `OFF` | Off. |
| `REC` | Bearing to the station only. |
| `T/R` | Bearing and distance. This is the normal position. |
| `A/A` | In this mod, neither bearing nor distance: there is no other aircraft to measure against. |

TACAN needs at least one generator on line: on battery alone it stays off. `TACAN PWR` is a switch on the instrument panel. `NORM` is the everyday position. `ALT` takes power from another bus if the first one has failed.

The Morse ident repeats every 30 seconds. It tells you that you have the right station: Batumi, channel 16, sends BTM (`-... - --`). Kobuleti is on channel 67.

> **NOTE**
> Besides the stations on the map you receive ships and vehicles that the mission gives an X-mode TACAN. The mod follows them along the route written in the mission: if a script or trigger moves the ship, the needle points to where the ship should have been. Tankers are not received. Channels run from 1 to 126; the knob goes up to 129, but nothing is there.

### How far it reaches

![TACAN range against altitude (estimate).](../img/07_portata_en.svg){.larga}

The higher you climb, the farther you receive: the mod works out how far the radio horizon reaches (estimate). Beyond 300 nautical miles you receive nothing in any case. The mod ignores mountains: down in a valley the real signal would fade sooner.

When the signal goes, TACAN remembers the bearing for 5 seconds and the distance for 10. A tight turn does not lose it at once. When the signal returns, locking takes about 3 seconds (estimate).

## Reading the BDHI

![The BDHI with heading 060° and a TACAN station at 095° and 24 miles; beside it, the same situation from above.](../img/07_bdhi.jpg){.larga}

| N. | What you read | In the figure |
|---|---|---|
| 1 | Index at the top: your heading | 060° |
| 2 | Double needle, number 2: course to the station | 095° |
| 3 | Window: distance in nautical miles | 24 |
| 4 | Single needle, number 1: UHF/ADF | Still at the top: the radio is not at `ADF` |
| 5 | Moving card | Turned by the compass |

The BDHI combines compass and TACAN. Your heading is at the top. The tip of the double needle lies on the course that takes you to the station. The window gives the distance.

**Flying to the station**

1. Read the tip of needle 2.
2. Turn until the tip is under the index at the top.
3. Hold the heading: the distance must go down.
4. As you pass over the station the needle swings round and points behind you.

> **TIP**
> Distance is measured in a straight line from aircraft to station. Overhead at 6000 feet it still reads 1 mile: that is your altitude.

![The three cases you may meet.](../img/07_bdhi_casi.jpg){.larga}

| N. | What you see | What it means |
|---|---|---|
| 1 | Needle 2 steady, distance in view | Locked. |
| 2 | Needle 2 steady, distance covered | Bearing only: you are at `REC`, or at `T/R` with the set still warming up. Or TACAN is off and the needle has stayed where it was: do not trust it. |
| 3 | Needle 2 turning slowly, distance covered | No signal: out of range, wrong channel, `A/A`, a failed set, or one turned on less than 90 seconds ago. |

### ADF: the single needle

ADF uses the UHF radio to show you where a transmission comes from. Use it to find a UHF beacon, an aircraft or a team on the ground that is transmitting.

```checklist
ADF
UHF frequency .. AS REQUIRED
UHF function .. ADF
BDHI needle 1 .. STEADY
# Cold aircraft: one minute of warm-up
```

The tip of needle 1 lies on the course to whoever is transmitting. There is no distance: ADF gives direction only. When the transmission ends the needle stays where it was (estimate), so a short call leaves you the last direction. Away from `ADF` the needle does not move.

The observer has the same instrument, repeating the pilot's.

## The compass

![The COMPASS panel. 1: annunciator, here at `+`. 2: `SLAVED` / `FREE`. 3: `PUSH TO SET`.](../img/07_bussola.jpg){.piccola}

The BDHI card is driven by a gyro, which slowly drifts when left alone. That is what the `SLAVED` / `FREE` switch is for.

| Position | When | What happens |
|---|---|---|
| `SLAVED` | always | The gyro corrects itself to magnetic north, at 2.5° per minute. |
| `FREE` | if the slaving has failed | The card is not corrected. It drifts 15° per hour times the sine of the latitude: at 42° that is 10° per hour. |

**Aligning the card**

1. `SLAVED` / `FREE` - `SLAVED`.
2. Look at the annunciator: if the pointer sits on `+` or on the dot, the card is out.
3. `PUSH TO SET` - push and turn toward the sign shown.
4. Let go when the pointer is centred. The card moves 5° per second (estimate).

If the error is small you can leave it alone: in `SLAVED` it corrects itself. The annunciator is only valid in `SLAVED`.

### The standby compass

![The standby compass, to the left of the gunsight.](../img/07_bussola_magnetica.jpg)

It needs no power. Read it only in straight, level flight at constant speed: in turns and while accelerating it is wrong, just like the real one. In our test, accelerating eastward, it was off by 20°.

> **WARNING**
> Without power the BDHI card stops at once and is no longer valid: fly on the standby compass. After 60 seconds (estimate) the gyro loses its reference too: once power is back, realign the card.

## What has been tested in DCS

| Tested | Not yet tested |
|---|---|
| Tower answers only on the right frequency | Volume and hiss, by ear |
| Radio silent at `OFF` | Channels changed in the editor |
| Easy communications: the radio tunes the tower by itself | Wingmen and JTAC on the radio |
| Ground crew from the radio menu | Radio used in a cold aircraft |
| Compass in `SLAVED`, in `FREE`, and standby compass | TACAN lock on Batumi and Kobuleti |
| `ADF` on two radio beacons | VHF-FM and HF: towers, units and online voice |
| TACAN of Kutaisi, the Tarawa and a carrier | SRS in flight, with other people; IFF read by a controller |

## Sources

- Compass: NAVAIR 01-OV10D-1, p. 7-1.
- Intercom and microphone: NAVAIR 01-OV10D-1, pp. 7-2 to 7-5.
- UHF radio: NAVAIR 01-OV10D-1, pp. 7-5 and 7-6.
- VHF-FM: NAVAIR 01-OV10D-1, pp. 7-6 to 7-8. HF: pp. 7-8 and 7-9.
- IFF: NAVAIR 01-OV10D-1, pp. 7-12 to 7-16. For the warm-up the manual gives 2 minutes on p. 7-16 and 5 on p. 7-14: the mod uses 2. Seat and IFF: p. 1-46.
- SRS: the mod's `SRS/autoload.lua`, checked with SRS 2.5.0.1.
- TACAN and BDHI: NAVAIR 01-OV10D-1, pp. 7-10 to 7-12.
- Electrical buses: NAVAIR 01-OV10D-1, pp. 1-23 to 1-25.
