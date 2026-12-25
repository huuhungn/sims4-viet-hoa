# Checks a SimsVietHoa install against the SHA256SUMS.txt of its release and explains, in Vietnamese, what to fix. Read-only: it changes no file or setting.
param(
    [string[]]$GameFolder,                                  # test hook: the "The Sims 4" user folders, the one in use first
    [string]$Locale,                                        # test hook: the game language
    [string]$Sums = (Join-Path $PSScriptRoot 'SHA256SUMS.txt'),
    [switch]$Text                                           # print the report instead of showing a window
)
$ErrorActionPreference = 'Stop'
$lines = New-Object System.Collections.Generic.List[string]
$script:bad = 0; $script:warn = 0
function Add-Ok($t) { $lines.Add("[ĐÚNG] $t") }
function Add-Bad($t) { $script:bad++; $lines.Add("[SAI] $t") }
function Add-Warn($t) { $script:warn++; $lines.Add("[CHÚ Ý] $t") }

# No full path in the report: players paste it into public issues and it holds the Windows user name.
function Test-Install($folder, $locale) {
    $ini = Join-Path $folder 'Options.ini'
    $scriptsOn = $true
    if (Test-Path -LiteralPath $ini) {
        $opt = Get-Content -LiteralPath $ini -Raw
        $scriptsOn = $opt -match '(?im)^\s*scriptmodsenabled\s*=\s*1'
        if ($opt -match '(?im)^\s*modsdisabled\s*=\s*0') { Add-Ok 'Game đang bật mod.' }
        else { Add-Bad 'Game đang tắt mod. Vào Game Options > Other, tích "Enable Custom Content and Mods", bấm Apply Changes, rồi thoát hẳn và mở lại game.' }
    } else { Add-Warn 'Chưa thấy file Options.ini. Hãy mở game một lần tới màn hình chính, thoát ra, rồi kiểm tra lại.' }

    if ($locale -and $locale -ne 'en_US') { Add-Bad "Ngôn ngữ game đang là $locale. Đổi về English trong launcher, vì bản dịch thay chữ tiếng Anh." }
    elseif ($locale) { Add-Ok 'Ngôn ngữ game là English.' }
    else { Add-Warn 'Không đọc được ngôn ngữ của game. Hãy tự xem trong launcher: phải là English.' }

    $mods = Join-Path $folder 'Mods'
    if (-not (Test-Path -LiteralPath $mods)) { Add-Bad 'Chưa có thư mục Mods. Mở game một lần để game tự tạo thư mục này.'; return }
    $root = (Get-Item -LiteralPath $mods).FullName.TrimEnd('\')
    $files = @(Get-ChildItem -LiteralPath $mods -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'SimsVietHoa*' })
    $rel = { param($f) 'Mods' + $f.FullName.Substring($root.Length) }
    $depth = { param($f) $f.DirectoryName.Substring($root.Length).Split([char[]]'\', [StringSplitOptions]::RemoveEmptyEntries).Count }

    $known = @{}
    if (Test-Path -LiteralPath $Sums) {
        foreach ($l in Get-Content -LiteralPath $Sums) { if ($l -match '^([0-9a-fA-F]{64})\s+(.+?)\s*$') { $known[($Matches[2] -split '/')[-1]] = $Matches[1] } }
    }

    if (-not $known.Count) { Add-Warn 'Thiếu file SHA256SUMS.txt nên không biết bản đang cài có phải bản mới không. Hãy giải nén cả gói kiểm tra rồi mở lại.' }

    $font = @($files | Where-Object { $_.Name -like 'SimsVietHoa_Font*.package' })
    $main = @($files | Where-Object { $_.Extension -eq '.package' -and $_.Name -notlike 'SimsVietHoa_Font*' })
    $save = @($files | Where-Object { $_.Extension -eq '.ts4script' })

    if ($main.Count -eq 0) { Add-Bad 'Không thấy file dịch SimsVietHoa.package trong thư mục Mods.' }
    if ($main.Count -gt 1) { Add-Bad ('Có nhiều file dịch cùng lúc, chỉ giữ file mới nhất: ' + (($main | Sort-Object LastWriteTime -Descending | ForEach-Object { & $rel $_ }) -join '; ')) }
    if ($font.Count -eq 0) { Add-Bad 'Không thấy file phông SimsVietHoa_Font.package. Thiếu file này, chữ có dấu hiện thành ô vuông.' }
    if ($font.Count -gt 1) { Add-Bad ('Có nhiều file phông, chỉ giữ một: ' + (($font | ForEach-Object { & $rel $_ }) -join '; ')) }
    if ($save.Count -gt 1) { Add-Bad ('Có nhiều file SaveText, chỉ giữ một: ' + (($save | ForEach-Object { & $rel $_ }) -join '; ')) }

    foreach ($f in $main + $font + $save) {
        $name = & $rel $f
        $isScript = $f.Extension -eq '.ts4script'
        if ((& $depth $f) -gt $(if ($isScript) { 1 } else { 5 })) { Add-Bad "$name nằm quá sâu nên game không đọc. Chuyển nó ra gần thư mục Mods hơn."; continue }
        $magic = New-Object byte[] 4
        try {
            $s = [IO.File]::Open($f.FullName, 'Open', 'Read', 'ReadWrite'); $sha = [Security.Cryptography.SHA256]::Create()
            try { [void]$s.Read($magic, 0, 4); $s.Position = 0; $hash = [BitConverter]::ToString($sha.ComputeHash($s)) -replace '-' } finally { $s.Dispose(); $sha.Dispose() }
        } catch { Add-Warn "Không đọc được $name. Hãy thoát game rồi kiểm tra lại."; continue }
        if ([Text.Encoding]::ASCII.GetString($magic, 0, $(if ($isScript) { 2 } else { 4 })) -cne $(if ($isScript) { 'PK' } else { 'DBPF' })) { Add-Bad "$name bị hỏng. Giải nén lại gói tải về rồi chép lại file này."; continue }
        if ($known.Count -and -not $known.ContainsKey($f.Name)) { Add-Bad "$name không thuộc bản phát hành này, là bản cũ. Xoá nó rồi chép file mới vào." }
        elseif (-not $known.Count) { Add-Ok "Có file $name." }
        elseif ($known[$f.Name] -eq $hash) { Add-Ok "$name đúng là file của bản phát hành này." }
        else { Add-Bad "$name khác file của bản phát hành này: có thể là bản cũ hoặc chép chưa xong. Chép đè lại file mới." }
    }
    if ($save.Count -and -not $scriptsOn) { Add-Bad 'Có mod SaveText nhưng "Script Mods Allowed" đang tắt. Bật mục này trong Game Options > Other rồi mở lại game.' }

    $zip = @($files | Where-Object { $_.Extension -in '.zip', '.rar', '.7z' })
    if ($zip.Count -and $main.Count -and $font.Count) { Add-Warn 'Có file nén SimsVietHoa trong Mods. Game không đọc file nén, nên có thể xoá.' }
    elseif ($zip.Count) { Add-Bad ('Có file nén trong Mods, game không đọc được. Giải nén ra trước: ' + (($zip | ForEach-Object { & $rel $_ }) -join '; ')) }
    $otherFont = @(Get-ChildItem -LiteralPath $mods -Recurse -File -Filter '*font*.package' -ErrorAction SilentlyContinue | Where-Object { $_.Name -notlike 'SimsVietHoa*' })
    if ($otherFont.Count) { Add-Warn ('Có phông khác, có thể đè phông tiếng Việt nếu chữ hiện ô vuông: ' + (($otherFont | ForEach-Object { & $rel $_ }) -join '; ')) }
}

try {
    if (-not $GameFolder) {
        # The game uses the Documents folder Windows reports; the others are where a copy lands by mistake.
        $docs = @([Environment]::GetFolderPath('MyDocuments'), "$env:USERPROFILE\Documents")
        if ($env:OneDrive) { $docs += "$env:OneDrive\Documents" }
        $GameFolder = @($docs | Where-Object { $_ } | ForEach-Object { "$_\Electronic Arts\The Sims 4" } | Select-Object -Unique)
        foreach ($k in 'HKLM:\SOFTWARE\Maxis\The Sims 4', 'HKLM:\SOFTWARE\WOW6432Node\Maxis\The Sims 4') {
            if (-not $Locale) { $Locale = (Get-ItemProperty -Path $k -Name Locale -ErrorAction SilentlyContinue).Locale }
        }
        if (Get-Process -Name 'TS4_x64', 'TS4_DX9_x64' -ErrorAction SilentlyContinue) { Add-Warn 'Game đang mở. Thay đổi trong thư mục Mods chỉ có tác dụng sau khi thoát hẳn và mở lại game.' }
    }
    if (Test-Path -LiteralPath $GameFolder[0]) { Test-Install $GameFolder[0] $Locale }
    else { Add-Bad 'Không thấy thư mục Documents\Electronic Arts\The Sims 4. Mở game một lần để game tự tạo. Nếu thư mục có tên khác, ngôn ngữ game chưa phải English.' }
    foreach ($g in $GameFolder | Select-Object -Skip 1) {
        if ((Test-Path -LiteralPath "$g\Mods" -ErrorAction SilentlyContinue) -and (Get-ChildItem -LiteralPath "$g\Mods" -Recurse -File -Filter 'SimsVietHoa*' -ErrorAction SilentlyContinue)) {
            Add-Warn 'Có file Việt hoá trong một thư mục Documents khác (thường là do OneDrive) mà game không dùng. Hãy chép vào thư mục Documents mà Windows mở khi bấm Documents.'
        }
    }
} catch {
    # The raw error holds full paths, so it stays out of the report.
    Add-Bad "Không kiểm tra hết được (lỗi $($_.Exception.GetType().Name)). Hãy thoát game rồi kiểm tra lại."
}
$head = if ($bad) { "Có $bad chỗ cần sửa." } elseif ($warn) { 'Không thấy lỗi, có chỗ nên xem lại.' } else { 'Bản cài đúng. Mở game là có chữ tiếng Việt.' }
# Problems first, then hints, then what is fine: a long report hid the lines that need work.
$groups = '[SAI]', '[CHÚ Ý]', '[ĐÚNG]' | ForEach-Object { $tag = $_; ($lines | Where-Object { $_.StartsWith($tag) }) -join "`r`n" } | Where-Object { $_ }
$report = "$head`r`n`r`n" + ($groups -join "`r`n`r`n")
if ($Text) { $report }
else {
    Add-Type -AssemblyName System.Windows.Forms
    $icon = if ($bad) { 'Error' } elseif ($warn) { 'Warning' } else { 'Information' }
    [void][Windows.Forms.MessageBox]::Show("$report`r`n`r`nNhấn Ctrl+C để chép kết quả này khi báo lỗi.", 'Kiểm tra bản cài Sims Việt Hoá', 'OK', $icon)
}
exit [int]($bad -gt 0)
