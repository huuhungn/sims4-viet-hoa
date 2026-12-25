# Self-test for KiemTra.ps1 on synthetic game folders. Run it with Windows PowerShell 5.1, the version players have.
$ErrorActionPreference = 'Stop'
$tmp = Join-Path ([IO.Path]::GetTempPath()) ("kiemtra-" + [guid]::NewGuid())
$script:failed = 0
function New-Game($ini = "[options]`r`nscriptmodsenabled = 1`r`nmodsdisabled = 0`r`n") {
    $g = Join-Path $tmp ([guid]::NewGuid()); [void](New-Item -ItemType Directory "$g\Mods")
    if ($ini) { Set-Content -LiteralPath "$g\Options.ini" $ini }
    $g
}
function Add-File($g, $rel, $body = 'DBPF-data') {
    $p = Join-Path "$g\Mods" $rel; [void](New-Item -ItemType Directory -Force (Split-Path $p))
    [IO.File]::WriteAllText($p, $body); $p
}
function Add-Good($g) { [void](Add-File $g 'SimsVietHoa.package'); [void](Add-File $g 'SimsVietHoa_Font.package') }
function Test-Case($name, $folders, $code, $expect, $locale = 'en_US', $sums = "$tmp\SHA256SUMS.txt") {
    $out = & powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [Text.Encoding]::UTF8; & '$PSScriptRoot\KiemTra.ps1' -GameFolder $(($folders | ForEach-Object { "'$_'" }) -join ',') -Locale '$locale' -Sums '$sums' -Text; exit `$LASTEXITCODE" | Out-String
    $ok = $LASTEXITCODE -eq $code -and $out.Contains($expect) -and -not $out.Contains($tmp)
    if (-not $ok) { $script:failed++ }
    "{0} {1}" -f $(if ($ok) { 'PASS' } else { "FAIL (exit $LASTEXITCODE)`n$out" }), $name
}
[Console]::OutputEncoding = [Text.Encoding]::UTF8
try {
    [void](New-Item -ItemType Directory $tmp)
    $g = New-Game; Add-Good $g
    $h = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes("$g\Mods\SimsVietHoa.package"))).Replace('-', '').ToLower()
    $s = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([Text.Encoding]::UTF8.GetBytes('PK..'))).Replace('-', '').ToLower()
    Set-Content "$tmp\SHA256SUMS.txt" "$h  Mods/SimsVietHoa.package`r`n$h  Mods/SimsVietHoa_Font.package`r`n$s  TuyChon/SimsVietHoa_SaveText/SimsVietHoa_SaveText.ts4script"
    Test-Case 'good install' $g 0 'Bản cài đúng'
    Test-Case 'no checksum file' $g 0 'Thiếu file SHA256SUMS.txt' 'en_US' "$tmp\none"
    Test-Case 'other game language' $g 1 'Đổi về English' 'fr_FR'
    Test-Case 'unknown game language' $g 0 'Không đọc được ngôn ngữ' ''
    $x = New-Game; Test-Case 'empty second game folder' @($g, $x) 0 'Bản cài đúng'
    Test-Case 'files in the folder the game does not use' @($x, $g) 1 'mà game không dùng'
    Test-Case 'second folder on a missing drive' @($g, 'Q:\none\The Sims 4') 0 'Bản cài đúng'
    $x = New-Game; Add-Good $x; [void](Add-File $x 'SimsVietHoa.package' 'DBPF-older'); Test-Case 'file differs from the release' $x 1 'khác file của bản phát hành này'
    $x = New-Game; Add-Good $x; [void](Add-File $x 'SimsVietHoa_20261223.package'); Test-Case 'old dated file next to the new one' $x 1 'Có nhiều file dịch'
    $x = New-Game; [void](Add-File $x 'SimsVietHoa_20261223.package'); [void](Add-File $x 'SimsVietHoa_Font.package'); Test-Case 'only an old dated file' $x 1 'là bản cũ'
    $x = New-Game; Add-Good $x; $lock = [IO.File]::Open("$x\Options.ini", 'Open', 'Read', 'None')
    try { Test-Case 'locked options file' $x 1 'Không kiểm tra hết được' } finally { $lock.Dispose() }

    $x = New-Game "modsdisabled = 1`r`nscriptmodsenabled = 1"; Add-Good $x; Test-Case 'mods off' $x 1 'Game đang tắt mod'
    $x = New-Game $null; Add-Good $x; Test-Case 'game never started' $x 0 'Options.ini'
    $x = New-Game; Test-Case 'nothing installed' $x 1 'Không thấy file dịch'
    $x = New-Game; [void](Add-File $x 'SimsVietHoa.package'); Test-Case 'font missing' $x 1 'Không thấy file phông'
    $x = New-Game; [void](Add-File $x 'SimsVietHoa-20261225.zip' 'PK'); Test-Case 'zip not extracted' $x 1 'Giải nén ra trước'
    $x = New-Game; Add-Good $x; [void](Add-File $x 'SimsVietHoa-20261225.zip' 'PK'); Test-Case 'zip left next to a good install' $x 0 'có thể xoá'
    $x = New-Game; Add-Good $x; [void](Add-File $x 'SimsVietHoa.package' 'oops'); Test-Case 'damaged file' $x 1 'bị hỏng'
    $x = New-Game; [void](Add-File $x 'a\b\c\d\e\f\SimsVietHoa.package'); [void](Add-File $x 'SimsVietHoa_Font.package'); Test-Case 'too many subfolders' $x 1 'nằm quá sâu'
    $x = New-Game "modsdisabled = 0`r`nscriptmodsenabled = 0"; Add-Good $x; [void](Add-File $x 'SimsVietHoa_SaveText\SimsVietHoa_SaveText.ts4script' 'PK..'); Test-Case 'script mods off with SaveText' $x 1 'Script Mods Allowed'
    $x = New-Game; Add-Good $x; [void](Add-File $x 'UI\Other_Font.package'); Test-Case 'another font, hint before the fine lines' $x 0 "xem lại.`r`n`r`n[CHÚ Ý] Có phông khác"
    $x = New-Game "modsdisabled = 0`r`nscriptmodsenabled = 0"; Add-Good $x; [void](Add-File $x 'SimsVietHoa_SaveText\SimsVietHoa_SaveText.ts4script' 'PK..'); Test-Case 'problems come first' $x 1 "cần sửa.`r`n`r`n[SAI]"
} finally { Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue }
if ($script:failed) { "$($script:failed) failed"; exit 1 }
'All passed'
exit 0   # without it the exit code of the last checked case leaks to the caller
