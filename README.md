# The Sims 4 Vietnamese translation

A free, fan-made Vietnamese translation of The Sims 4, built and checked with
[sims4-translation-hub](https://github.com/huuhungn/sims4-translation-hub).
Not affiliated with or endorsed by Electronic Arts.

Download the latest zip from [Releases](../../releases). Each release states the game
version it was tested on and the SHA-256 of every file.

## What is in a release

| File | What it does |
| --- | --- |
| `Mods/SimsVietHoa_<date>.package` | Translated game text (all packs). Copy into the game's `Mods` folder. |
| `DungPhongViet.exe` | Builds the Vietnamese UI font on your PC from your own game files and puts it in `Mods`. |
| `VaTenThu.exe` | Optional: Vietnamese weekday names in the calendar and clock by patching your own `TS4_x64.exe`, with a backup and a restore button. |
| `HUONG-DAN.txt` | Install guide for players (Vietnamese). |
| `SHA256SUMS.txt` | Checksums of every file in the zip. |

No file from EA or from a font vendor is redistributed: the font and the weekday names
are produced on the player's own machine from the game they installed. The tools never
connect to the network.

## Install in short

1. Set the game language to English (the translation replaces the English text).
2. In the game, enable Game Options > Other > Enable Custom Content and Mods, then quit.
3. Copy the `Mods` folder content into `Documents\Electronic Arts\The Sims 4\Mods`.
4. Run `DungPhongViet.exe` once (again after every game update).
5. Optional: run `VaTenThu.exe` as administrator and choose the in-place patch
   (again after every game update or repair).

## Game versions

Release 2026-12-18 was checked in game on 1.130.87 (Origin-style launcher, including ZLOrigin's Run game button):
translated menus, the Vietnamese font, and Vietnamese weekday names on the clock (patched in place).

The text package works on any recent version: strings added by newer game patches stay
in English until the next release. Both tools find what they change by content, not by
a fixed offset, and refuse to change anything they do not recognise.

## Source and building

- `tools/VaTenThu`: C# source, `Build.ps1` compiles it with the .NET Framework 4 compiler that ships with Windows.
  `SafetyTests.exe <new scratch dir> <copy of TS4_x64.exe>` runs the safety checks on a copy, never on the game folder.
- `tools/DungPhongViet`: Python source; `uv sync --python 3.14` then `build_exe.sh` builds the exe with PyInstaller.
  The exe bundles Shapely and GEOS (LGPL-2.1, source at https://github.com/libgeos/geos); see `THIRD-PARTY.txt` in the release.

The tool source is under the MIT licence (`LICENSE`). The Sims 4 is a trademark of Electronic Arts.

## Reporting a problem

Open an issue with the English text, the Vietnamese text you saw, and a screenshot.
