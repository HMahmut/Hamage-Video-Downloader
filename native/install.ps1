$ErrorActionPreference='Stop'
& (Join-Path $PSScriptRoot 'HamageNative.exe') --install
if($LASTEXITCODE -ne 0){throw 'Install failed'}
