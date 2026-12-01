# Registers one exact Web Store ID with an already installed, unmodified Stable helper.
# No admin rights, registry edits, downloads, process termination or execution-policy changes.
[CmdletBinding(SupportsShouldProcess=$true)]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-p]{32}$')][string]$ExtensionId,
    [string]$InstallDirectory = (Join-Path $env:LOCALAPPDATA 'HamageVideoDownloader-v0.4')
)
$ErrorActionPreference = 'Stop'
if ($ExtensionId -cnotmatch '^[a-p]{32}$') { throw 'The store ID must contain exactly 32 lowercase letters a-p.' }
$expectedHelperSHA256 = '362e665d3b261bb61afa4f2f5cd42b06e9027549fddcce4beac081a256ed7d34'
$root = [IO.Path]::GetFullPath($InstallDirectory).TrimEnd('\')
function Assert-PlainPath([string]$path) {
    $item = Get-Item -LiteralPath $path -Force
    if ($item -is [IO.FileInfo]) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked paths are not accepted.' }
        $item = $item.Directory
    }
    while ($null -ne $item) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked paths are not accepted.' }
        $item = $item.Parent
    }
}
Assert-PlainPath $root
$manifestPath = Join-Path $root 'com.hamage.video_downloader.json'
$configPath = Join-Path $root 'config.json'
Assert-PlainPath $manifestPath
Assert-PlainPath $configPath
$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
$config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
if ($manifest.name -cne 'com.hamage.video_downloader' -or $manifest.type -cne 'stdio') { throw 'Unexpected native host.' }
$binary = [IO.Path]::GetFullPath([string]$manifest.path)
if (-not $binary.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase) -or [IO.Path]::GetFileName($binary) -cne 'HamageNative.exe') {
    throw 'Helper path must be inside the specified installation.'
}
Assert-PlainPath $binary
if ((Get-FileHash -LiteralPath $binary -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expectedHelperSHA256) { throw 'Helper differs from the approved Stable binary.' }
$origins = @(@($config.allowedOrigins) + @($manifest.allowed_origins))
foreach ($origin in $origins) {
    if ($origin -cnotmatch '^chrome-extension://[a-p]{32}/$') { throw 'Existing origin is invalid; refusing to broaden access.' }
}
$origins = @($origins + "chrome-extension://$ExtensionId/" | Sort-Object -Unique)
$newConfig = $config | ConvertTo-Json -Depth 20 | ConvertFrom-Json
$newManifest = $manifest | ConvertTo-Json -Depth 20 | ConvertFrom-Json
$newConfig.allowedOrigins = $origins
$newConfig | Add-Member -NotePropertyName allowLoopback -NotePropertyValue $false -Force
$newManifest.allowed_origins = $origins
Write-Output "Validated Stable helper. Exact origins after registration: $($origins -join ', ')"
if (-not $PSCmdlet.ShouldProcess($root, 'Back up config/manifest and authorize the specified store extension ID')) { return }
$backup = Join-Path $root ('store-origin-backup-' + [Guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($backup) | Out-Null
Copy-Item -LiteralPath $configPath -Destination (Join-Path $backup 'config.json')
Copy-Item -LiteralPath $manifestPath -Destination (Join-Path $backup 'com.hamage.video_downloader.json')
$utf8 = New-Object System.Text.UTF8Encoding($false)
try {
    [IO.File]::WriteAllText($configPath, ($newConfig | ConvertTo-Json -Depth 20), $utf8)
    [IO.File]::WriteAllText($manifestPath, ($newManifest | ConvertTo-Json -Depth 20), $utf8)
    $verifiedConfig = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
    $verifiedManifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    if (@($verifiedConfig.allowedOrigins) -notcontains "chrome-extension://$ExtensionId/" -or @($verifiedManifest.allowed_origins) -notcontains "chrome-extension://$ExtensionId/") { throw 'Read-back verification failed.' }
} catch {
    Copy-Item -LiteralPath (Join-Path $backup 'config.json') -Destination $configPath -Force
    Copy-Item -LiteralPath (Join-Path $backup 'com.hamage.video_downloader.json') -Destination $manifestPath -Force
    throw
}
Write-Output "Registered. Existing exact origins preserved; loopback disabled. Backup: $backup"
Write-Output 'Close and reopen the Hamage popup. Check Local helper connected / FFmpeg. Rerun this registration after reinstalling the Stable helper.'
