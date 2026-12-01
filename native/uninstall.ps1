$ErrorActionPreference='Stop'
& (Join-Path $PSScriptRoot 'HamageNative.exe') --uninstall
if($LASTEXITCODE -ne 0){throw 'Uninstall failed'}
