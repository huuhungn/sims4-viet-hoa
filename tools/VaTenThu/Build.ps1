$ErrorActionPreference = 'Stop'
$compiler = 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$common = @('/nologo', '/codepage:65001', '/reference:System.Windows.Forms.dll', '/reference:System.Drawing.dll', '/reference:System.Core.dll')
# Product asks for Administrator (game folders are often under Program Files); the test harness stays asInvoker so it runs from a normal shell.
& $compiler @common "/win32manifest:$PSScriptRoot\app.manifest" /target:winexe "/out:$PSScriptRoot\VaTenThu.exe" "$PSScriptRoot\VaTenThu.cs"
if ($LASTEXITCODE -ne 0) { throw 'Product build failed.' }
& $compiler @common "/win32manifest:$PSScriptRoot\app.test.manifest" /target:exe /main:SafetyTests "/out:$PSScriptRoot\SafetyTests.exe" "$PSScriptRoot\VaTenThu.cs" "$PSScriptRoot\SafetyTests.cs"
if ($LASTEXITCODE -ne 0) { throw 'Test harness build failed.' }
Write-Output 'Build passed: VaTenThu.exe and SafetyTests.exe.'
