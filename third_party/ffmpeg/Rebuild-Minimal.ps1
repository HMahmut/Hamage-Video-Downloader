param([switch]$VerifyOnly)
$ErrorActionPreference='Stop'
$buildRoot='C:\HamageFFBuild'
$manifest=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'toolchain-lock.json') -Raw | ConvertFrom-Json
$bootstrap=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'msys2-bootstrap-fixed.json') -Raw | ConvertFrom-Json
function Get-LockedFile([string]$Url,[string]$File,[string]$SHA256) {
 if(!(Test-Path -LiteralPath $File)) {
  $web=New-Object Net.WebClient
  try{$web.DownloadFile($Url,$File)}finally{$web.Dispose()}
 }
 if((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash -ne $SHA256){throw ('Checksum mismatch: '+[IO.Path]::GetFileName($File))}
}
function Invoke-BuildShell([string]$Command,[switch]$AllowCoreExit) {
 $env:MSYSTEM='UCRT64';$env:CHERE_INVOKING='1'
 & (Join-Path $buildRoot 'usr\bin\bash.exe') --login -c $Command
 if($LASTEXITCODE -ne 0 -and !$AllowCoreExit){throw ('Build command failed, exit '+$LASTEXITCODE)}
}
function Verify-Tools {
 $expected=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'tools-manifest.json') -Raw | ConvertFrom-Json
 foreach($name in @('ffmpeg.exe','ffprobe.exe')) {
  $path=Join-Path $buildRoot ('opt\hamage\bin\'+$name)
  if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expected.files.$name.sha256){throw ('Rebuilt binary differs: '+$name+'. Preserve logs; do not label the result identical.')}
 }
 Write-Output 'Both tool hashes match the recorded build.'
}
if($VerifyOnly){Verify-Tools;exit}
if(Test-Path -LiteralPath $buildRoot){throw 'C:\HamageFFBuild already exists. Preserve its work; use a clean build host or explicitly clean your own earlier build first.'}
[Diagnostics.Process]::GetCurrentProcess().PriorityClass='BelowNormal'
$temporary=Join-Path ([IO.Path]::GetTempPath()) ('HamageBootstrap-'+[guid]::NewGuid().ToString('N'))
$null=New-Item -ItemType Directory -Path $temporary
try {
 $archive=Join-Path $temporary 'msys2.tar.xz'
 Get-LockedFile $bootstrap.asset.browser_download_url $archive ($bootstrap.asset.digest -replace '^sha256:','')
 & tar.exe -xf $archive -C $temporary
 if($LASTEXITCODE -ne 0){throw 'Verified MSYS2 archive extraction failed'}
 $source=[IO.Path]::GetFullPath((Join-Path $temporary 'msys64'))
 if(!$source.StartsWith([IO.Path]::GetFullPath($temporary)+'\',[StringComparison]::OrdinalIgnoreCase) -or [IO.Path]::GetFullPath($buildRoot) -ne 'C:\HamageFFBuild'){throw 'Unexpected bootstrap paths'}
 Move-Item -LiteralPath $source -Destination $buildRoot
 [IO.File]::WriteAllText((Join-Path $buildRoot 'HAMAGE-BUILD-OWNER.txt'),'Hamage source build; created by Rebuild-Minimal.ps1')
 Invoke-BuildShell 'true'
 $cache=Join-Path $buildRoot 'build\package-cache';$null=New-Item -ItemType Directory -Path $cache -Force
 $packages=@($manifest.packages | Where-Object {$_.archive})
 foreach($package in $packages) {
  $record=$package.archive;$file=Join-Path $cache $record.file
  Get-LockedFile $record.source $file $record.sha256
  if(!$record.signatureSHA256){throw ('Missing locked signature: '+$record.file)}
  Get-LockedFile ($record.source+'.sig') ($file+'.sig') $record.signatureSHA256
 }
 $core=@($packages | Where-Object {$_.name -eq 'pacman'})
 if($core.Count -eq 1) {
  Invoke-BuildShell ('pacman -U --needed --noconfirm /build/package-cache/'+$core[0].archive.file) -AllowCoreExit
  Invoke-BuildShell ('test "$(pacman -Q pacman)" = "pacman '+$core[0].version+'"')
 }
 Invoke-BuildShell 'find /build/package-cache -maxdepth 1 -name "*.pkg.tar.zst" ! -name "pacman-*" -print0 | xargs -0 pacman -U --needed --noconfirm'
 $inventory=Join-Path $buildRoot 'build\installed-packages.txt'
 Invoke-BuildShell 'pacman -Q > /build/installed-packages.txt'
 $actual=@(Get-Content -LiteralPath $inventory | Sort-Object)
 $expected=@($manifest.packages | ForEach-Object {$_.name+' '+$_.version} | Sort-Object)
 if(@(Compare-Object $expected $actual).Count){throw 'Installed toolchain differs from lock; do not continue with rolling upgrades'}
 $python=Join-Path $buildRoot 'ucrt64\bin\python.exe'
 & $python -I (Join-Path $PSScriptRoot 'fetch-sources.py')
 if($LASTEXITCODE -ne 0){throw 'Locked source verification/extraction failed'}
 $script=Join-Path $PSScriptRoot 'build-minimal.sh'
 $hash=(Get-FileHash -LiteralPath $script -Algorithm SHA256).Hash.Substring(0,12).ToLowerInvariant()
 $name='build-minimal-'+$hash+'.sh'
 Copy-Item -LiteralPath $script -Destination (Join-Path $buildRoot ('build\'+$name))
 # The running script is immutable; resumable stages validate recipe fingerprints.
 Invoke-BuildShell ('mkdir -p /build/logs; set -o pipefail; /usr/bin/bash /build/'+$name+' 2>&1 | tee /build/logs/rebuild.log')
 Verify-Tools
}finally{
 $resolved=[IO.Path]::GetFullPath($temporary)
 $tempBase=[IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\')+'\'
 if($resolved.StartsWith($tempBase,[StringComparison]::OrdinalIgnoreCase) -and (Split-Path $resolved -Leaf) -match '^HamageBootstrap-[a-f0-9]{32}$'){Remove-Item -LiteralPath $resolved -Recurse -Force}
}
