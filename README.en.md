# OV-10D Bronco for DCS World

[Italiano](README.md) · [Download](https://github.com/army7111/dcs-ov10d-bronco/releases) · [Report a problem](https://github.com/army7111/dcs-ov10d-bronco/issues) · [Changes](CHANGELOG.md)

A free, open source mod: a flyable Marine OV-10D Bronco for DCS World, built **from scratch**. No file comes from other mods or from Eagle Dynamics.

![Banking (render of the model)](blender/renders/amici/3_virata.jpg)

**Status: test version.** You can fly it, fight with it and land it, but things are missing and something will not work. It has been tested on very few PCs, with DCS 2.9.34,
mostly by automated flights. The [limits](#known-limits) are listed below. Code comments and most technical documents are in Italian.

## What is in it

- **Our own flight model**, in C++, tuned to the aircraft manuals: progressive stall, propeller slipstream, two T76 turboprops with reverse, damage and failures.
- **Clickable cockpit** for pilot and observer: keys `1` and `2`. Of 202 controls, 158 work; the rest work in part, only with SRS, or just move.
- **AN/AAS-37 sensor**: turret with an infrared picture, tracker and laser ranging.
- **Weapons the Bronco really carried**, each with its source in [`reference/armamento_storico.md`](reference/armamento_storico.md): four M60Cs, rockets, bombs, gun pods, AIM-9, flares.
- **Radios**: UHF, FM and HF, TACAN, ADF and IFF, with SRS support.
- **Seven missions** in the Caucasus, kneeboard, flight manual and checklists in English and Italian.

![The pilot's seat (render of the model)](blender/renders/amici/5_abitacolo.jpg)

## Install

You need Windows with DCS World 2.9, and about 3 GB of free space. The missions use the free Caucasus map.

1. From the [Releases](https://github.com/army7111/dcs-ov10d-bronco/releases/latest) page download `OV-10D_Updater.exe`.
2. Close DCS, open the program and press `Install`.

That is all: you never have to come back to GitHub. To update, open the same program and press `Update`. Your bindings and other mods are left alone.

The `Liveries` page of the same program installs and removes liveries with one click. Want to make one? There is a [kit](livree/README.md#paint-a-livery-for-the-ov-10d).

![The updater](tools/updater/finestra.png)

It is not signed, so Windows may warn you. The [code is open](tools/updater/README.md#english): that page says what it does, what it does not do, and how to check that the file comes from this source.

**By hand:** if you already have a version, delete its folder first. Download `OV-10D_Bronco_<version>.zip`, extract it and copy the `OV-10D-Open` folder from the zip to `Saved Games\DCS\Mods\aircraft` (on some PCs the first folder is called `DCS.openbeta`). Opening it must show `entry.lua` straight away.

In DCS the aircraft is called `OV-10D Bronco (open)`. Check your axes before flying, and read the [installation chapter](docs/manuale/en/02_installation.md) if something goes wrong.
To remove the mod, just delete the folder.

> Do not copy `mod/OV-10D` from this repository to play: it is the development version and writes diagnostic logs.

## Manuals

- [Flight manual (PDF)](mod/OV-10D/Doc/OV-10D_Flight_Manual_EN.pdf) and [printable A5 checklists (PDF)](mod/OV-10D/Doc/OV-10D_Checklist_A5_EN.pdf). They are also in the zip, in the `Doc` folder.
- In the game: a six-page kneeboard, `RShift + K`.

## Known limits

- Multiplayer has not been tested. The observer's seat cannot be taken by a second player.
- The laser measures range as if the ground were flat and does not designate targets for weapons. The tracker holds a point on the ground, not an object.
- The FLIR picture uses undocumented DCS interfaces: a game update can switch it off. It can be left out, and the symbology stays.
- On one engine the aircraft performs better than the real one.
- Dropping paratroops in flight does not work. On the ground soldiers board and leave.
- Only SRS sees the IFF, because DCS has no transponder.
- Some of the data are estimates: they are marked `STIMA` in the code.

The full list, item by item, is in [REALISMO.md](REALISMO.md) (Italian); the one for pilots is in [chapter 13 of the manual](docs/manuale/en/13_appendices.md#known-limits).

## Report a problem

Open an [issue](https://github.com/army7111/dcs-ov10d-bronco/issues), in English or Italian: one per problem, with the mod and DCS versions and the file `Saved Games\DCS\Logs\dcs.log`.
The log may contain your Windows user name: check it first. For security problems see [SECURITY.md](SECURITY.md).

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

The repository is large: `git clone --depth 1` fetches only the latest version. To contribute, read [CONTRIBUTING.md](CONTRIBUTING.md).
The flight model also builds as the `OV-10A` variant, with `fm/build.ps1 -Variant A`.

## Licence and trademarks

Code GPL-3.0-or-later; models, textures, sounds and documents CC BY-SA 4.0; some parts CC BY 4.0. Details in [LICENSE.md](LICENSE.md).

THIS MATERIAL IS NOT MADE OR SUPPORTED BY EAGLE DYNAMICS SA.
DCS World is a trademark of Eagle Dynamics SA. Names and trademarks of Boeing, North American, Rockwell and the U.S. Marine Corps belong to their owners and are used only to
describe the historical aircraft. Independent project, neither affiliated with nor endorsed by any of them. For simulation only, never for real flying.
