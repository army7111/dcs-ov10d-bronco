# Installation and first steps

![The OV-10D against the light](../img/02_apertura.jpg){.apertura}

Download the updater, install the mod, assign your axes. Ten minutes and you are ready to fly.

The only unusual item is the pair of condition levers: with a spare axis you can work them from your controller, and without one a single key will do.

> **AT A GLANCE**
> - Download `OV-10D_Updater.exe`, open it and press `Install`. To update, just open it again.
> - Stick, rudder and throttles are axes. Default keys cover the commands you need most; click the rest with the mouse or assign them.
> - Got two throttles? Clear the axis from `Throttles (both)` and use `Throttle Left` and `Throttle Right`.
> - No condition axis? Use `LAlt + P`.
> - Reverse is a key you hold down: `LAlt + R`.

## Installing the mod

1. From the project’s `Releases` page on GitHub, download `OV-10D_Updater.exe`.
2. Close DCS and open the program. It finds the DCS folder by itself; press `Change` to pick another one.
3. Press `Install`. It also puts two test missions, `OV10_PRIMO_VOLO` and `OV10_PROVA_COMPLETA`, in the DCS `Missions` folder. The [ready-made missions](#ready-made-missions) are already inside the mod.
4. Start DCS.

![The updater has found a new version](../img/02_updater_en.jpg)

The aircraft is called `OV-10D Bronco (open)`. You will find it among the aircraft in the mission editor.

You never have to go back to GitHub: keep the program and open it now and then. If there is a new version, press `Update`.

> **NOTE**
> The program is not signed, so Windows may warn you. The code is open: `tools/updater` on GitHub says what it does and how to check it. If your antivirus blocks it, do not disable it: install by hand.

### By hand

![From here to there](../img/02_cartelle_en.svg){.larga}

1. Download the zip `OV-10D_Bronco_` with the version number, extract all of it and close DCS.
2. Open your DCS saved-games folder. It is inside `Saved Games` and is called `DCS` or `DCS.openbeta`.
3. Go into `Mods`, then `aircraft`. If they are not there, create them.
4. Copy the `OV-10D-Open` folder from the zip there.
5. Check it: opening `OV-10D-Open` must show the file `entry.lua` straight away, not another folder.
6. Start DCS.

> **NOTE**
> The `mod/OV-10D` folder of the project on GitHub is for developers: it writes diagnostic logs. Developers do not copy it, they link it with the script `tools/install_mod.ps1`. The guide is in `docs/COMPILARE.md`.

## If something goes wrong

| What you see | What to do |
|---|---|
| The aircraft is not in the editor | You have one folder too many: `entry.lua` must sit directly in `OV-10D-Open`. |
| The aircraft is there but you cannot fly it | A file is missing from the `bin` folder. Copy the whole folder again: it must hold `OV10D_FM.dll` and `OV10_AV.dll`. |
| You want to fly without the FLIR picture | Set `FLIR_DLL = false` in `entry.lua`. The symbology stays. |
| You deleted `OV10_AV.dll` | Also set `FLIR_DLL = false`, or DCS will not let you into the aircraft. |
| The files cannot be replaced | DCS is holding them open. Close it and try again. |
| Trouble after a DCS update | The mod uses undocumented DCS interfaces, which can change. Check for a newer version. |

## Your first flight in five minutes

1. In the mission editor place an `OV-10D Bronco (open)` on a runway, with a hot start.
2. Set the pilot to `Player` and start the mission.
3. Assign your axes as described below.
4. Lower the flaps one step with `F`.
5. Check that the condition levers are at `T.O./LAND`. After a hot start they already are.
6. Throttles forward. At 80 knots, pull gently.
7. Above 110 knots: gear up with `G`, flaps up with `LShift + F`.

To come back, see the [landing pattern](05_procedures.md#descent-and-approach).

## Ready-made missions

The mod comes with seven missions in the Caucasus, the free map. They use only units included in DCS, with text in English and Italian.

In the main menu open `INSTANT ACTION`, choose the aircraft and the `Caucasus` map:

| Mission | How it starts | What you do |
|---|---|---|
| Free Flight | In the air, 4000 ft | Tour the plain around Kutaisi |
| Cold Start | Kutaisi, parking 5 | Start up, taxi and take off |
| Takeoff | On the runway, engines running | Climb above 1000 ft |
| Landing | On final, 4 miles | Land and stop |
| Ground Attack | In the air, 2500 ft | Hit five vehicles with rockets and guns |
| Night FLIR | In the air, sensor already cold | Look for a parked convoy and a moving one |

In `MISSION`, under the aircraft, you find **Forward Air Controller**: take off from Kutaisi, find a supply point, mark it with white phosphorus, destroy the trucks and come back to land.

> **NOTE**
> All seven missions load and start in DCS. Nobody has played them to the end yet.

## Axes to assign

In DCS open the options, then the controls, and choose the `OV-10D Bronco (open)` profile. Switch to the axis category.

| Axis in the game | Assigned by default | What it does |
|---|---|---|
| `Roll`, `Pitch`, `Rudder` | yes | Stick and rudder pedals |
| `Throttles (both)` | yes | Both throttles together |
| `Throttle Left`, `Throttle Right` | no | One throttle per engine |
| `Condition Levers (both)` | no | Both condition levers together |
| `Condition Lever Left`, `Condition Lever Right` | no | One condition lever per engine |
| `Wheel Brakes (both)` | no | Both brakes on one axis |
| `Wheel Brake Left`, `Wheel Brake Right` | no | Differential toe brakes |
| `Target tracking sight: slew horizontal`, `slew vertical` | no | Moves the FLIR turret |

> **NOTE**
> The stick models the pilot’s effort. At high speed the same joystick travel moves the elevator less; at low speed it moves it more. If pitch feels twitchy, try a gentle curve on the `Pitch` axis first.

## Two throttles and two condition levers

![The two throttles in front, the two condition levers beside them](../img/02_manette.jpg)

Each engine has two levers. The throttle asks for power; the procedures call it the power lever. The condition lever chooses how the propeller works, and shuts off the fuel.

With a dual throttle:

1. Clear the axis from `Throttles (both)`. If you leave it, it will fight the other two.
2. Assign `Throttle Left` and `Throttle Right`.

With two more axes to spare:

1. Assign `Condition Lever Left` and `Condition Lever Right`, or a single axis to `Condition Levers (both)`.
2. Lever forward: `T.O./LAND`. Lever back: `NORMAL FLIGHT`. If it works the wrong way round, invert the axis.

![The zones along each travel](../img/02_assi_en.svg){.larga}

Without spare axes, `LAlt + P` swaps the two positions. To shut down or feather, use the mouse on the lever or the engine stop keys.

> **NOTE**
> On the ground the first 8% of the travel runs from `GROUND IDLE` to `FLIGHT IDLE`. Above about 30 knots this holds only once you have asked for reverse (estimate). In the air, throttle fully back is already flight idle.

## Reverse, brakes and steering

**Reverse.** Hold `LAlt + R` and the throttle now asks for reverse. The further forward you push it, the harder you slow down. It only works with the wheels on the ground. There are also `Propeller Reverse LEFT only` and `RIGHT only` commands with no default key: handy with a dual throttle.

**Brakes.** `W` presses both fully. With an axis you can meter them.

**Parking brake.** Hold `W`, press `RCtrl + B`, release `W`. To take it off, just press the brakes fully again.

**Steering.** The nose wheel follows the pedals up to about 25 knots; faster than that it castors freely, and you hold the runway with rudder and brakes. On the real aircraft it only steers while a button is held: `LShift + S` selects that mode, and then you hold `S` to steer.

> **TIP**
> Put `LAlt + R` on a throttle button that you can hold while moving the lever. When landing you will need both at once.

## Useful options

- **Easy communication.** With this option on, the radio menu tunes the UHF for you.
- **Mirrors.** `LCtrl + M` turns them on and off. They cost frame rate.
- **Unlimited fuel and immortality.** The mod honours both DCS options.
- **Kneeboard.** `RShift + K` opens a 6-page summary in flight. The complete checklists are in this manual and in the printable A5 PDF, in the mod’s `Doc` folder.
- **Mouse.** The cockpit switches can be clicked. The circuit breakers are the exception: nearly all are only drawn. Many also have a command you can assign, one per position.

The full list of commands is in [chapter 12](12_controls.md).

## Updating and removing

To update, use `OV-10D_Updater.exe`: it replaces the whole folder and leaves your assigned keys alone. The previous version stays in `OV-10D_Aggiorna`, next to `Mods`.

The `Liveries` page of the same program shows the ones in the catalogue: `Install` puts them in DCS, `Remove` moves them to the Recycle Bin. With `+` you add one you already have. They show up the next time DCS starts.

![The liveries page](../img/02_livree_en.jpg)

To paint one, there is a kit in the `livree` folder of the project on GitHub.

By hand: delete `OV-10D-Open` and copy the new folder. Do not mix the two versions.

Up to 0.2.0 the mod was called `OV-10A-Open`. The updater removes that folder and carries your keys and liveries over to the new name. By hand, delete it yourself, because with two copies DCS loads two Broncos. Then copy the contents of `Config\Input\OV-10A-Open` into `Config\Input\OV-10D-Open`, creating it if missing. Save any liveries you had put inside the mod first. In missions you had saved, place the aircraft again.

To remove the mod, just delete the folder. The controls you assigned stay in the DCS saved games and come back if you reinstall it.

## Sources

- Axis names, travel zones, options: the mod’s input files and flight model, version 0.3.2.
- Condition lever positions: NAVAIR 01-OV10D-1, section 1.
