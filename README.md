# The Sims 4 Vietnamese translation

A free, fan-made Vietnamese translation of The Sims 4, built and checked with
[sims4-translation-hub](https://github.com/huuhungn/sims4-translation-hub).
Not affiliated with or endorsed by Electronic Arts.

Download the latest zip from [Releases](../../releases). Each release states the game
version it was tested on and the SHA-256 of every file.

## What is in a release

The main download, `SimsVietHoa-<date>.zip`, holds only mod files: no program to run.

| File | What it does |
| --- | --- |
| `Mods/SimsVietHoa_<date>.package` | Translated game text (all packs). |
| `Mods/SimsVietHoa_Font.package` | Vietnamese UI font, drawn only from SIL OFL fonts (Public Sans, Noto Sans). |
| `HUONG-DAN.txt` | Install guide for players (Vietnamese). |
| `FONT-LICENSES.txt`, `SHA256SUMS.txt` | Font licences and checksums. |

Optional, separate download: `VaTenThu-<date>.zip`. Weekday names (Monday, "Thur." on the clock) are stored in
`TS4_x64.exe`, which no mod can reach. `VaTenThu.exe` patches the player's own copy in place, with a backup and a
restore button; it has to be run again after each game update or repair.

## Install in short

1. Set the game language to English (the translation replaces the English text).
2. In the game, enable Game Options > Other > Enable Custom Content and Mods, then quit.
3. Copy both files from `Mods` into `Documents\Electronic Arts\The Sims 4\Mods`.

## Game versions

Release 2026-12-18 was checked in game on 1.130.87: translated menus, the OFL font (titles, small capitals, body
text, notifications) and, with the optional patch, Vietnamese weekday names on the clock. The text package keeps
working after game updates; strings added by newer patches stay in English until the next release.

## Verifying downloads

No file in the releases is Authenticode-signed (there is no paid certificate), so Windows can show
"Unknown publisher" or SmartScreen for `VaTenThu.exe`. Its origin can be checked instead:

- `VaTenThu-<date>.zip` is built by the `Build VaTenThu` workflow on a GitHub runner from `tools/VaTenThu`, and GitHub
  attests its build provenance. Check the zip or the exe with
  `gh attestation verify VaTenThu.exe --repo huuhungn/sims4-viet-hoa`.
- Every release lists SHA-256 checksums in `SHA256SUMS.txt`, and each zip carries its own copy.
- The main zip holds no program at all, only `.package` mod files and text.

## Font package

`tools/SimsVietHoa_Font/build_ofl_font.py` rebuilds the font package from the game's `UI.package`, Public Sans and
Noto Sans. It replaces the five Latin text fonts with OFL glyphs, empties the CJK fonts (third-party commercial
fonts) and keeps EA's icon font and the movie container unchanged so the game can load it. Details and licences:
`FONT-LICENSES.txt`.

## Source and building

- `tools/VaTenThu`: C# source, `Build.ps1` compiles it with the .NET Framework 4 compiler that ships with Windows.
  `SafetyTests.exe <new scratch dir> <copy of TS4_x64.exe>` runs the safety checks on a copy, never on the game folder.
- `tools/SimsVietHoa_Font`: Python 3.12+ with fonttools, numpy and skia-pathops (`uv sync`), then
  `uv run python build_ofl_font.py <UI.package> <PublicSans[wght].ttf> <NotoSans[wdth,wght].ttf> <out.package>`.
  The release package was built from game 1.130.87 with the google/fonts variable fonts
  `PublicSans[wght].ttf` (sha256 d75a7dc1a27eb9e336d5b33f55489d2ecb5621bf694d5c43b2415bce2ca830a8) and
  `NotoSans[wdth,wght].ttf` (sha256 bfb7bb691513f12e734dc346c03a03f784912432d7e3fa8e56efcf906fe86b3d); the build is
  deterministic, so the same inputs give the same package bytes.

The tool source is under the MIT licence (`LICENSE`); the font package follows the SIL OFL 1.1 for its font parts. The Sims 4 is a trademark of Electronic Arts.

## Reporting a problem

Open an issue with the English text, the Vietnamese text you saw, and a screenshot.
