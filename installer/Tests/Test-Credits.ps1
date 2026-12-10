$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$root=Split-Path -Parent $PSScriptRoot
. (Join-Path $root 'Core\Credits.ps1')
$data=Get-Content -LiteralPath (Join-Path $root 'Documentation\credits.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if ($data.entries.Count -ne 255) { throw 'Credits must cover the complete current modlist.' }
$dialog=New-PSCreditsDialog -CreditsPath (Join-Path $root 'Documentation\Credits.txt')
try {
    if (-not $dialog.Tag.Body.ReadOnly -or -not $dialog.Tag.Body.DetectUrls) { throw 'Credits must be read-only with selectable source links.' }
    if ($dialog.Tag.Body.Text -notmatch 'LarannKiar' -or $dialog.Tag.Body.Text -notmatch 'Brendan Borthwick' -or $dialog.Tag.Body.Text -notmatch 'not yet verified') { throw 'Creator credits or attribution status is missing.' }
    $dialog.Show();[Windows.Forms.Application]::DoEvents()
    $dialog.Tag.Search.Text='LarannKiar';$dialog.Tag.Next.PerformClick();[Windows.Forms.Application]::DoEvents()
    if ($dialog.Tag.Body.SelectedText -ne 'LarannKiar') { throw 'Credit search failed.' }
    $dialog.Tag.Search.Text='this-credit-does-not-exist-671f4';$dialog.Tag.Next.PerformClick()
    if ($dialog.Tag.Status.Text -notmatch '^No match') { throw 'Missing search feedback failed.' }
    $dialog.ClientSize=New-Object Drawing.Size(520,440);$dialog.PerformLayout();[Windows.Forms.Application]::DoEvents()
    if ($dialog.Tag.Body.Width -gt $dialog.ClientSize.Width -or $dialog.Tag.Body.Height -gt $dialog.ClientSize.Height) { throw 'Credits do not fit a small window.' }
    $dialog.Close()
} finally { $dialog.Dispose() }
$missing=New-PSCreditsDialog -CreditsPath (Join-Path $root 'Documentation\missing-credits-fixture.txt')
try { if ($missing.Tag.Body.Text -notmatch 'Extract the complete installer ZIP') { throw 'Missing credits recovery failed.' } }
finally { $missing.Dispose() }
Write-Host 'Credits checks passed: coverage, local text, provenance status, URL support, search, resize and missing-file recovery.'
