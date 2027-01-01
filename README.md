# OV-10D for DCS World

[Italiano](README.it.md) · [Download](https://github.com/army7111/dcs-ov10d-bronco/releases) · [Report a problem](https://github.com/army7111/dcs-ov10d-bronco/issues) · [Changes](CHANGELOG.md) · [Discord](https://discord.gg/kyygh55HP9)

An OV-10D to fly in DCS World: free, with its source open to everyone, and built **from scratch**, with no files taken from other mods or from Eagle Dynamics. I make it in my spare time, for the community.

![Banking (render of the model)](blender/renders/esterno/virata.jpg)

**This is a test version.** You can fly it, fight with it and land it, but some things are missing and others will not work. So far it has been tested on very few PCs, with DCS 2.9.34 and mostly by automated flights. Before you download it, have a look at the [known limits](#known-limits). Code comments and most technical documents are in Italian.

## What is in it

- **Flight model** in C++, tuned to the aircraft manuals: progressive stall, propeller slipstream, two T76 turboprops with reverse thrust, damage and failures.
- **Clickable cockpit** for pilot and observer (keys `1` and `2`). Of the 202 controls, 158 work; the others work only in part or only with SRS, or move with no effect.
- **AN/AAS-37 FLIR sensor**: an infrared turret with a tracker and a laser rangefinder.
- **Weapons the OV-10 really carried**: four M60C machine guns, rockets, bombs, machine-gun and cannon pods, AIM-9s and flares. Each one has [its source](reference/armamento_storico.md).
- **Radios**: UHF, FM and HF, TACAN, ADF and IFF, with SRS support.
- **Seven missions** in the Caucasus, a kneeboard, a flight manual and checklists in English and Italian.

![The pilot's seat (render of the model)](blender/renders/abitacolo/in_volo.jpg)

## Install

You need Windows, DCS World 2.9 and about 3 GB of free space. The Caucasus map, used by the missions, is free.

1. Download `OV-10D_Updater.exe` from the [releases page](https://github.com/army7111/dcs-ov10d-bronco/releases/latest).
2. Close DCS, open the program and press `Install`.

To update the mod, open the same program and press `Update`: there is no need to come back to GitHub. Your bindings and other mods are left alone.

From the `Liveries` page you can install and remove the available ones. If you want to paint one, there is a [kit](livree/README.md#paint-a-livery-for-the-ov-10d).

![The updater](tools/updater/finestra.png)

The program is not signed, so Windows may warn you. If you want to check it before opening it, [this page](tools/updater/README.md#english) has the code, what it does and does not do, and how to verify that the executable comes from this source.

If you prefer to install by hand, the steps are in [chapter 2 of the manual](docs/manuale/en/02_installation.md#by-hand). You need the zip from the release, not the `mod/OV-10D` folder of this repository: that is the development version and it writes diagnostic logs.

In DCS the aircraft is called `OV-10D Bronco (open)`. Check your axes before the first flight: the condition levers and the brakes, for example, have to be assigned by hand.

To remove the mod, delete `Saved Games\DCS\Mods\aircraft\OV-10D-Open` (on some PCs `DCS` is `DCS.openbeta`). Your bindings and the liveries you added stay where they are.

## Manuals

- [Flight manual (PDF)](mod/OV-10D/Doc/OV-10D_Flight_Manual_EN.pdf) and [printable A5 checklists (PDF)](mod/OV-10D/Doc/OV-10D_Checklist_A5_EN.pdf). They are also in the `Doc` folder of the mod.
- In the game: a six-page kneeboard, `RShift + K`.

## Known limits

- Multiplayer has been tried very little so far. The observer's seat cannot be taken by a second player.
- The laser measures range as if the ground were flat and does not designate targets for weapons. The tracker holds a point on the ground, not an object: if a vehicle moves, it leaves the reticle.
- The FLIR picture uses undocumented DCS interfaces: a game update could make it disappear. You can switch it off, and the symbology stays.
- On one engine the aircraft is more forgiving than the real one: for example, it reaches a higher altitude.
- The paratroop drop has been tested in single player and tried only briefly on a server. The mission needs a script: it is in the `Missions` folder of the mod.
- Only SRS sees the IFF, because DCS has no transponder.
- Some of the data are estimates: they are marked `STIMA` in the code.

The full list is in [REALISMO.md](REALISMO.md) (Italian); the limits that matter in flight are in [chapter 13 of the manual](docs/manuale/en/13_appendices.md#known-limits).

## Report a problem

If you find a problem, report it: it helps me a lot. Open one [issue](https://github.com/army7111/dcs-ov10d-bronco/issues) per problem, in English or Italian, with the mod and DCS versions and the file `Saved Games\DCS\Logs\dcs.log`.
Check it before attaching it: it may contain your Windows user name.

For questions, or just to talk about the mod, there is the [Discord server](https://discord.gg/kyygh55HP9).

For security problems see [SECURITY.md](SECURITY.md).

## For developers

| Folder | Contents |
|---|---|
| `mod/OV-10D/` | the mod: Lua, EDM models, textures, sounds, DLLs |
| `fm/` | C++ flight model and test bench ([README](fm/README.md), Italian) |
| `avionics/` | the FLIR picture in C++, a separate DLL |
| `blender/` | exterior model and cockpit, with the scripts that generate them |
| `tools/` | checks, sounds, manual, missions, package ([README](tools/README.md), Italian) |
| `docs/` | manual sources and the [build guide](docs/COMPILARE.md) (English summary at the end) |
| `reference/` | technical notes and [sources](reference/README.md) (Italian) |

Contributions are welcome. The rules are in [CONTRIBUTING.md](CONTRIBUTING.md).

The repository is large: `git clone --depth 1` fetches only the latest version. The flight model also builds as the `OV-10A` variant, with `fm/build.ps1 -Variant A`.

## Licence and trademarks

The whole project is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). You may use it, change it and publish your version for free, crediting this project and under the same licence. You may not sell it, not even modified. Details are in [LICENSE.md](LICENSE.md).

THIS MATERIAL IS NOT MADE OR SUPPORTED BY EAGLE DYNAMICS SA.

DCS World is a trademark of Eagle Dynamics SA. Names and trademarks of Boeing, North American, Rockwell and the U.S. Marine Corps belong to their owners and are used only to describe the historical aircraft. This is an independent project, neither affiliated with nor endorsed by them. It is for simulation only: never use it as a reference for flying a real aircraft.
