<#
Copies an unpacked release, adds a Llama Logic manifest to each mod file and updates SHA256SUMS.txt, so PlumbBuddy can name
the mod, warn when the font is missing and warn when two builds of the translation are installed. The source files stay as they are.

  pwsh tools/PlumbBuddy/Add-Manifest.ps1 -Source <unpacked release> -Out <new folder> -Version 2026.12.25 [-Earlier hashes.json]

-Earlier is the manifest-hashes.json of the last release that had manifests: its hashes are carried on as replaced builds.
Writes manifest-hashes.json for the next release. The library is downloaded from NuGet once, pinned by hash.
Needs PowerShell 7.5 or newer (.NET 9).
#>
param(
    [Parameter(Mandatory)][string]$Source, [Parameter(Mandatory)][string]$Out,
    [Parameter(Mandatory)][ValidatePattern('^\d{4}\.\d{2}\.\d{2}(\.\d+)?$')][string]$Version,
    [string]$Earlier, [string]$Lib = (Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'svh-manifest-lib')
)
$ErrorActionPreference = 'Stop'
# Absolute paths: .NET resolves relative ones against the folder the process started in, not the current one.
$Source, $Out, $Lib = $Source, $Out, $Lib | ForEach-Object { [IO.Path]::TrimEndingDirectorySeparator($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($_)) }
if (Test-Path $Out) { throw "$Out exists" }
$work = "$Out.partial"; if (Test-Path $work) { throw "$work is left from a run that failed: delete it first" }
$repo = 'https://github.com/huuhungn/sims4-viet-hoa'

[void](New-Item -ItemType Directory -Force $Lib)
foreach ($p in & ([scriptblock]::Create((Get-Content -Raw "$PSScriptRoot/packages.psd1")))) {
    $id = $p.Id.ToLower(); $file = Join-Path $Lib "$id.$($p.Version).nupkg"
    if (-not (Test-Path $file)) { Invoke-WebRequest "https://api.nuget.org/v3-flatcontainer/$id/$($p.Version)/$id.$($p.Version).nupkg" -OutFile $file }
    $bytes = [IO.File]::ReadAllBytes($file)   # read once: what is checked is what is loaded
    if ([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)) -ne $p.Sha256) { Remove-Item $file; throw "$($p.Id): wrong SHA-256" }
    $zip = [IO.Compression.ZipArchive]::new([IO.MemoryStream]::new($bytes))
    try {
        foreach ($e in $zip.Entries | Where-Object FullName -Like "lib/$($p.Lib)/*.dll") {
            $m = [IO.MemoryStream]::new(); $s = $e.Open(); $s.CopyTo($m); $s.Dispose(); $m.Position = 0
            if ($e.Name -notin ([AppDomain]::CurrentDomain.GetAssemblies() | ForEach-Object { "$($_.GetName().Name).dll" })) { [void][Runtime.Loader.AssemblyLoadContext]::Default.LoadFromStream($m) }
        }
    } finally { $zip.Dispose() }
}

$model = [LlamaLogic.Packages.Models.ModFileManifest.ModFileManifestModel]
$old = if ($PSBoundParameters.ContainsKey('Earlier')) { Get-Content -Raw $Earlier | ConvertFrom-Json -AsHashtable } else { @{} }
if ($PSBoundParameters.ContainsKey('Earlier') -and ('SimsVietHoa', 'SimsVietHoa_Font', 'SimsVietHoa_SaveText' | Where-Object { -not $old[$_] })) { throw "$Earlier is not a manifest-hashes.json" }
$hashes = [ordered]@{}
function New-Manifest($key, $name, $description) {
    $m = $model::new()
    $m.Name = $name; $m.Description = $description; $m.Version = $Version; $m.Url = "$repo/releases/latest"; $m.ContactUrl = "$repo/issues"
    $m.Creators.Add('huuhungn')
    $m.Exclusivities.Add("huuhungn:$key")   # two files with the same value are reported as "keep only one"
    # A resource key that never changes: FNV-1 64 of the lower-case name, high bit set, like the PlumbBuddy editor does.
    $m.TuningName = "huuhungn:${key}_manifest"
    [uint64]$f = 14695981039346656037
    foreach ($b in [Text.Encoding]::UTF8.GetBytes($m.TuningName.ToLowerInvariant())) { $f = [uint64](([bigint]$f * 1099511628211) -band [uint64]::MaxValue) -bxor $b }
    $m.TuningFullInstance = $f -bor 0x8000000000000000ul
    $m
}
function Complete-Manifest($m, $key, $hash) {
    $m.Hash = $hash; $hex = [Convert]::ToHexString([byte[]]$hash).ToLower()
    $before = @($old[$key] | Where-Object { $_ -and $_ -ne $hex })
    foreach ($h in $before) { [void]$m.SubsumedHashes.Add([Collections.Immutable.ImmutableArray]::Create([byte[]][Convert]::FromHexString($h))) }
    $hashes[$key] = @($hex) + $before
}
function Add-PackageManifest($path, $m, $key) {
    $pkg = [LlamaLogic.Packages.DataBasePackedFile]::new($path, $false)
    try {
        $model::DeleteModFileManifests($pkg)
        foreach ($k in $pkg.GetKeys()) { [void]$m.HashResourceKeys.Add($k) }
        Complete-Manifest $m $key ($model::GetModFileHash($pkg, $m.HashResourceKeys))
        $model::SetModFileManifest($pkg, $m); $pkg.Save()
    } finally { $pkg.Dispose() }
}

Copy-Item -Recurse $Source $work
$font = New-Manifest 'SimsVietHoa_Font' 'Sims Việt Hoá - Phông chữ' 'Phông có đủ dấu tiếng Việt cho bản Việt hoá The Sims 4.'
Add-PackageManifest "$work/Mods/SimsVietHoa_Font.package" $font 'SimsVietHoa_Font'

$main = New-Manifest 'SimsVietHoa' 'Sims Việt Hoá' 'Bản dịch tiếng Việt cho The Sims 4. Để ngôn ngữ game là English.'
$l = [LlamaLogic.Packages.Models.ModFileManifest.ModFileManifestModelRepurposedLanguage]::new(); $l.GameLocale = 'en-US'; $l.ActualLocale = 'vi-VN'
$main.RepurposedLanguages.Add($l)
$r = [LlamaLogic.Packages.Models.ModFileManifest.ModFileManifestModelRequiredMod]::new()
$r.Name = "$($font.Name) (bản $Version)"   # the version also tells someone with an older font what is wrong
$r.Creators.Add('huuhungn'); $r.Url = $font.Url; [void]$r.Hashes.Add($font.Hash)
$main.RequiredMods.Add($r)
Add-PackageManifest "$work/Mods/SimsVietHoa.package" $main 'SimsVietHoa'

$path = "$work/TuyChon/SimsVietHoa_SaveText/SimsVietHoa_SaveText.ts4script"
$m = New-Manifest 'SimsVietHoa_SaveText' 'Sims Việt Hoá - SaveText' 'Đổi mô tả tiếng Anh có sẵn trong save cũ sang tiếng Việt. Tùy chọn.'
$zip = [ICSharpCode.SharpZipLib.Zip.ZipFile]::new($path)
try {
    Complete-Manifest $m 'SimsVietHoa_SaveText' ($model::GetModFileHash($zip, $m.ExcludedEntries))
    $model::SetModFileManifest($zip, $m)
} finally { $zip.Close() }
$sums = Get-Content "$work/SHA256SUMS.txt" | ForEach-Object {
    $name = $_.Substring(66); "$((Get-FileHash -LiteralPath "$work/$name").Hash.ToLower())  $name"
}
[IO.File]::WriteAllText("$work/SHA256SUMS.txt", ($sums -join "`n") + "`n")
$hashes | ConvertTo-Json | Set-Content "$work/manifest-hashes.json"
Move-Item $work $Out   # last: a folder with the final name is always complete
$hashes.GetEnumerator() | ForEach-Object { "$($_.Key) $($_.Value[0]) replaces $($_.Value.Count - 1)" }
