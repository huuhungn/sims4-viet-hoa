# Development notes

For maintainers and anyone who wants to check or rebuild the files. Players: see the [README](../README.md) (Vietnamese).
The translation is built and checked with [sims4-translation-hub](https://github.com/huuhungn/sims4-translation-hub).

## What is in a release

The main download, `SimsVietHoa-<date>.zip`, holds only mod files: no program to run.

| File | What it does |
| --- | --- |
| `Mods/SimsVietHoa.package` | Translated game text (all packs). Up to v2026.12.23.2 the name held the release date. |
| `Mods/SimsVietHoa_Font.package` | Vietnamese UI font, drawn only from SIL OFL fonts (Public Sans, Noto Sans, Noto Sans CJK). |
| `TuyChon/SimsVietHoa_SaveText/SimsVietHoa_SaveText.ts4script` | Optional script mod: translates the premade household, lot, world and dynasty descriptions that a save stores as plain text. |
| `HUONG-DAN.txt` | Install guide for players (Vietnamese). |
| `FONT-LICENSES.txt`, `SHA256SUMS.txt` | Font licences and checksums. |

Optional, separate download: `VaTenThu-<date>.zip`. Weekday names (Monday, "Thur." on the clock) are stored in
`TS4_x64.exe`, which no mod can reach. `VaTenThu.exe` patches the player's own copy in place, with a backup and a
restore button; it has to be run again after each game update or repair.

Optional, separate download since release 2026-12-25: `KiemTra-<date>.zip` (`KiemTra.cmd`, `KiemTra.ps1` and the
`SHA256SUMS.txt` from inside `SimsVietHoa-<date>.zip`, not the release-level one). It reads the player's game settings and Mods folder and says in Vietnamese what to fix.
It changes nothing, and its report leaves out folder paths because players paste it into public issues.

## Game versions

Release 2026-12-18 was checked in game on 1.130.87: translated menus, the OFL font (titles, small capitals, body
text, notifications) and, with the optional patch, Vietnamese weekday names on the clock. Release 2026-12-18.3 adds
the clearer Vietnamese marks (checked in menus, Create a Sim, Build mode and dialogs) and the SaveText mod (checked on
a save whose premade descriptions were still English: households and worlds turn Vietnamese after a lot loads).
Release 2026-12-22 updates the translated text only (checked in game on 1.130.87: university enrolment, relationship
dynamics, death and ghost screens, plus a sample of the edited lines). Release 2026-12-23 updates the translated text
and adds the stars, hearts, music notes and the few Korean, Chinese and Japanese characters the text uses, which showed
as empty boxes before (every line that uses them was checked in a dialog on 1.130.87). Release 2026-12-23.2 changes 181 strings (all shown in a test dialog on
1.130.87.1020) and keeps the package name `SimsVietHoa_20261223.package`. Release 2026-12-25
rewords about 54,000 strings (checked in game on 1.130.87.1020: career, aspiration and preference panels, family trees,
gig cards, lessons and five premade households), removes the English she/her/hers from sentences about premade Sims,
and fixes the package name to `SimsVietHoa.package`. Release 2026-12-27
rewords about 4,800 strings, adds premade lot, household and dynasty names to SaveText, and is the first one with
PlumbBuddy manifests (the released files themselves were loaded in game on 1.130.87.1020). Release 2026-12-27.2
changes 308 strings, all shown in a test dialog on 1.130.87.1020. The text package keeps
working after game updates; strings added by newer patches stay in English until the next release.

`docs/THUAT-NGU.md` lists terms the translation uses. The terms come from the maintainer's glossary, the Vietnamese from
the labels the release ships; a term is left out when under 80% of the released sentences use that wording. The maintainer
regenerates it with a tool that needs the translation database (not in this repository), so do not edit it by hand.

## Verifying downloads

No file in the releases is Authenticode-signed (there is no paid certificate), so Windows can show
"Unknown publisher" or SmartScreen for `VaTenThu.exe`. Its origin can be checked instead:

- `VaTenThu-<date>.zip` is built by the `Build VaTenThu` workflow on a GitHub runner from `tools/VaTenThu`, and GitHub
  attests its build provenance. Check the zip or the exe with
  `gh attestation verify VaTenThu.exe --repo huuhungn/sims4-viet-hoa`.
- Every release lists SHA-256 checksums in `SHA256SUMS.txt`, and each zip carries a list of its own files
  (`KiemTra-<date>.zip` carries the list of the main zip instead).
- The main zip holds no program at all, only mod files (`.package` and the optional `.ts4script`) and text.

## SaveText mod (optional)

A save copies each premade household, lot, world and dynasty description as plain text when the game creates it, so no
`.package` can change those texts in an existing save. `tools/SimsVietHoa_SaveText` is a small script mod that, after a
lot loads, replaces each description that exactly matches a known English original, or the Vietnamese text an earlier
release of the mod wrote, with the current Vietnamese translation;
differences in spacing and line breaks are ignored. It matches by a 64-bit FNV-1a hash of the normalised English or earlier Vietnamese text, so the mod carries no
English game text; descriptions the player wrote are left alone. Cheat console command `vi.savetext` runs it again and
prints counts.

- Test: `python test_savetext.py` (Python 3.7 or newer, fakes only the game's runtime).
- Build: `build.ps1 -Python37 <path to python.exe 3.7>` compiles the source with Python 3.7, the game's version, and
  writes `build/SimsVietHoa_SaveText.ts4script`.

## Font package

`tools/SimsVietHoa_Font/build_ofl_font.py` rebuilds the font package from the game's `UI.package`, Public Sans and
Noto Sans. It replaces the five Latin text fonts with OFL glyphs, empties the CJK fonts (third-party commercial fonts)
and keeps EA's icon font and the movie container unchanged so the game can load it. `vi_marks.py` then rebuilds the
Vietnamese letters from the same OFL glyphs with the mark rules of `build_vi.py`: taller tilde, readable stacked marks
on capitals and a larger dot below, so the marks stay clear at game text sizes. `add_symbols.py` last adds the 43
symbols and Korean, Chinese and Japanese characters the Vietnamese text uses, from Noto Sans CJK; other text in those
scripts is not drawn while the font package is installed. Details and licences: [`FONT-LICENSES.txt`](../tools/SimsVietHoa_Font/FONT-LICENSES.txt).

## Source and building

- `tools/BaoLoi`: a web form to report a mistake without a GitHub account, live at <https://sims4-viet-hoa-bao-loi.huuhungn.workers.dev>. See its [README](../tools/BaoLoi/README.md).
- `tools/KiemTra`: the install check. `Test-KiemTra.ps1` runs it on synthetic game folders with Windows PowerShell 5.1.
- `tools/PlumbBuddy` (used from the first release after 2026-12-25): `Add-Manifest.ps1` copies an unpacked release and adds a
  [Llama Logic manifest](https://plumbbuddy.app) to its three mod files. PlumbBuddy users then see the mod's name and version,
  a warning when the font package is missing, and a warning when two builds with manifests are installed together. Packages
  from before the first release with manifests cannot be recognised, and PlumbBuddy does not announce new versions.
  Pass the `manifest-hashes.json` of the last release with `-Earlier`: without it a newer font looks like a missing one.
  Someone who updates only the text after the font changed is told that the font is missing: both files must be updated.
  The library (LlamaLogic.Packages, MIT) comes from NuGet, pinned by hash. `test_manifest.py` checks the result on its own.
- `tools/VaTenThu`: C# source, `Build.ps1` compiles it with the .NET Framework 4 compiler that ships with Windows.
  `SafetyTests.exe <new scratch dir>` runs the safety checks on a small synthetic exe, as CI does on every pull request.
  Add the path of a copy of `TS4_x64.exe` to run them on real data; never point it at the game folder.
- `tools/SimsVietHoa_Font`: Python 3.12+ (3.14 for the same bytes as the published file) with fonttools, numpy and skia-pathops (`uv sync`), then
  `uv run python build_ofl_font.py <UI.package> <PublicSans[wght].ttf> <NotoSans[wdth,wght].ttf> <ofl.package>`, then
  `uv run python vi_marks.py <ofl.package> <marks.package>`, then
  `uv run python add_symbols.py <marks.package> <NotoSansCJKsc-VF.ttf> SimsVietHoa_Font.package`.
  The release package was built from game 1.130.87 with the variable fonts
  `PublicSans[wght].ttf` (sha256 d75a7dc1a27eb9e336d5b33f55489d2ecb5621bf694d5c43b2415bce2ca830a8),
  `NotoSans[wdth,wght].ttf` (sha256 bfb7bb691513f12e734dc346c03a03f784912432d7e3fa8e56efcf906fe86b3d), both from
  google/fonts, and `NotoSansCJKsc-VF.ttf` 2.004 from notofonts/noto-cjk
  (sha256 990c807e79c25662a5a9ecf7f971baeb2bf2eab9a559e5ecf15cdfdb8561d21f); the build is
  deterministic, so the same inputs give the same package bytes: the first step gives sha256
  1494f5a4724a76247ab475821124dc8e96960ba481d43fdee34be2eb4e273623, the second
  3326f970899ceb8146ab3b26dc6c81d3caef2e53727a20b078a852f1cebf639a (release 2026-12-18.3), the third
  b447e40e7ec3e4411d9c96f90785baa00f6216d1c8b33c8f84a042f158d81dd9 (release 2026-12-23).

The tool source is under the MIT licence ([`LICENSE`](../LICENSE)); the font package follows the SIL OFL 1.1 for its font parts. The Sims 4 is a trademark of Electronic Arts.
