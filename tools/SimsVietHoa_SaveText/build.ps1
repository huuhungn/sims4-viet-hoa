<#
Build a Sims 4 script mod (.ts4script) from .\src with the game's Python 3.7, optionally install it.
  .\build.ps1 -Python37 <python.exe 3.7>            -> build\<name>.ts4script
  .\build.ps1 -Python37 <python.exe 3.7> -Install   -> also copy to Documents\Electronic Arts\The Sims 4\Mods\<name>\ (script mods: max 1 folder deep)
Close the game before -Install; -Install also deletes localthumbcache.package so the game picks up the change.
#>
param([switch]$Install, [string]$Name = 'SimsVietHoa_SaveText', [Parameter(Mandatory)][string]$Python37)
$ErrorActionPreference = 'Stop'
$py37 = $Python37
$src = Join-Path $PSScriptRoot 'src'; $out = Join-Path $PSScriptRoot 'build'
$stage = Join-Path $out 'stage'
Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item $src $stage -Recurse
& $py37 -m compileall -b -q -d $Name $stage  # -d: tracebacks show the mod name, not a path of this computer
if ($LASTEXITCODE) { throw 'compile failed' }
Get-ChildItem $stage -Recurse -Filter *.py | Remove-Item
Get-ChildItem $stage -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse
# Self-check: every .pyc must carry the Python 3.7 magic (3394 = 0x0D42) or the game ignores it.
foreach ($f in Get-ChildItem $stage -Recurse -Filter *.pyc) {
  $b = [IO.File]::ReadAllBytes($f.FullName)
  if ($b[0] -ne 0x42 -or $b[1] -ne 0x0D) { throw "$($f.Name) is not Python 3.7 bytecode" } }
$pkg = Join-Path $out "$Name.ts4script"; Remove-Item $pkg -ErrorAction SilentlyContinue
Add-Type -AssemblyName System.IO.Compression.FileSystem
# Write entries with '/' separators: PowerShell 5.1's CreateFromDirectory uses backslashes, which the game's zipimport cannot read.
$zip = [IO.Compression.ZipFile]::Open($pkg, 'Create')
try { foreach ($f in Get-ChildItem $stage -Recurse -File) {
  $rel = $f.FullName.Substring($stage.Length + 1).Replace([string][char]92, '/')
  [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $f.FullName, $rel) | Out-Null } } finally { $zip.Dispose() }
Remove-Item $stage -Recurse -Force
"built: $pkg ($((Get-Item $pkg).Length) bytes)"
if ($Install) {
  if (Get-Process TS4_x64, TS4_x64_fpb -ErrorAction SilentlyContinue) { throw 'close the game first' }
  $ts4 = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Electronic Arts\The Sims 4'
  $dest = Join-Path $ts4 "Mods\$Name"; New-Item -ItemType Directory -Force $dest | Out-Null
  Copy-Item $pkg $dest -Force
  Remove-Item (Join-Path $ts4 'localthumbcache.package') -ErrorAction SilentlyContinue
  "installed: $dest\$Name.ts4script"
}

