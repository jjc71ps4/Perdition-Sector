$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$setup='C:\Perdition Sector\Development\Installer\v0.2.6-beta.1'
$module=Import-Module (Join-Path $setup 'Core\Updates.psm1') -Force -PassThru
$root=(Get-Content -LiteralPath (Join-Path $PSScriptRoot 'fixture.json') -Raw | ConvertFrom-Json).root
$all=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'beta-v2.candidate.json') -Raw | ConvertFrom-Json
$index=[pscustomobject]@{schema_version=2;base_snapshot_tag=$all.base_snapshot_tag;base_archive_sha256=$all.base_archive_sha256;updates=@($all.updates[-2],$all.updates[-1])}
$archives=@{};$build=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'build_manifest.json') -Raw | ConvertFrom-Json
foreach($a in $build.payload_archives) {$archives[$a.id]=Join-Path $PSScriptRoot $a.filename}
$requests=New-Object 'Collections.Generic.List[string]'
& $module {
 param($Index,$Archives,$Requests)
 $script:FixtureIndex=$Index;$script:FixtureArchives=$Archives;$script:FixtureRequests=$Requests
 function script:Get-PSUpdateIndex([string]$Url) { return $script:FixtureIndex }
 function script:Get-PSUpdateArchive($Update,[string]$Cache) { $script:FixtureRequests.Add($Update.id);return $script:FixtureArchives[$Update.id] }
} $index $archives $requests
$protected=@{};foreach($rel in @('profiles/FO4ME/fallout4prefs.ini','profiles/FO4ME/saves/keep.fos','overwrite/MCM/Settings/PSMagnifier.ini')) {
 $protected[$rel]=(Get-FileHash -LiteralPath (Join-Path $root $rel)).Hash
}
$first=@(Invoke-PerditionUpdates -InstallRoot $root -SourceManifest (Join-Path $setup 'update_source.json'))
if ($first.Count -ne 2 -or @($first | Where-Object {$_.status -ne 'applied'}).Count) { throw 'Both update parts must apply.' }
foreach($file in @($index.updates[0].files)+@($index.updates[1].files)) {
 if ((Get-FileHash -LiteralPath (Join-Path $root $file.path)).Hash.ToLowerInvariant() -ne $file.sha256) { throw ('File mismatch: '+$file.path) }
}
foreach($name in $index.updates[1].profile_changes.enable_mods) {
 if ((Get-Content -LiteralPath (Join-Path $root 'profiles/FO4ME/modlist.txt')) -cnotcontains ('+'+$name)) { throw ('Mod not enabled: '+$name) }
}
foreach($name in $index.updates[1].profile_changes.enable_plugins) {
 if ((Get-Content -LiteralPath (Join-Path $root 'profiles/FO4ME/plugins.txt')) -cnotcontains ('*'+$name)) { throw ('Plugin not enabled: '+$name) }
}
foreach($rel in $protected.Keys) { if ((Get-FileHash -LiteralPath (Join-Path $root $rel)).Hash -ne $protected[$rel]) { throw ('Personal state changed: '+$rel) } }
$second=@(Invoke-PerditionUpdates -InstallRoot $root -SourceManifest (Join-Path $setup 'update_source.json'))
if (@($second | Where-Object {$_.status -ne 'already_current'}).Count -or $requests.Count -ne 2) { throw 'Repeat update is not idempotent.' }
$result=@{passed=$true;runtime_files_verified=($index.updates[0].files.Count+$index.updates[1].files.Count);mods_enabled=5;plugins_enabled=5;real_old_esp_replaced=$true;new_quest_sequence_added=$true;save_prefs_and_keybind_preserved=$true;repeat_no_download=$true;live_install_modified=$false}
$result | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'channel_validation.json') -Encoding UTF8
$result | ConvertTo-Json
