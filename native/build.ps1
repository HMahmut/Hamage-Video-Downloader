$ErrorActionPreference='Stop'
python -I -c "import sys; assert sys.version_info[:3] == (3,14,10), 'Use the audited CPython 3.14.10 runtime; do not downgrade'"
if($LASTEXITCODE -ne 0){throw 'Audited Python build runtime required'}

$project=Split-Path $PSScriptRoot -Parent
$build=Join-Path ([IO.Path]::GetTempPath()) ('Hamage-build-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $build | Out-Null
try {
python -I (Join-Path $PSScriptRoot 'prepare_tk.py') $build
if($LASTEXITCODE -ne 0){throw 'Tcl/Tk resource collection failed'}
$tclData=(Join-Path $build '_tcl_data')+';_tcl_data'
$tkData=(Join-Path $build '_tk_data')+';_tk_data'
python -I -m PyInstaller --onedir --console --exclude-module compression.zstd --exclude-module _zstd --add-data $tclData --add-data $tkData --add-data ((Join-Path $PSScriptRoot '_internal/tools')+';tools') --name HamageNative --distpath (Join-Path $build 'dist') --workpath (Join-Path $build 'work') --specpath $build (Join-Path $PSScriptRoot 'launcher.py')
if($LASTEXITCODE -ne 0){throw 'Native host build failed'}
Copy-Item (Join-Path $build 'dist/HamageNative/*') $PSScriptRoot -Recurse -Force

python -I -m PyInstaller --onedir --windowed --exclude-module compression.zstd --exclude-module _zstd --add-data $tclData --add-data $tkData --name Hamage-Kur --distpath (Join-Path $build 'dist') --workpath (Join-Path $build 'setup') --specpath $build (Join-Path $PSScriptRoot 'setup.py')
if($LASTEXITCODE -ne 0){throw 'Setup build failed'}
Copy-Item (Join-Path $build 'dist/Hamage-Kur/*') $project -Recurse -Force
Copy-Item (Join-Path $project 'Hamage-Kur.exe') (Join-Path $project 'Hamage-Kaldir.exe') -Force
} finally {
 $resolvedBuild=[IO.Path]::GetFullPath($build)
 $tempRoot=[IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd([IO.Path]::DirectorySeparatorChar)+[IO.Path]::DirectorySeparatorChar
 if($resolvedBuild.StartsWith($tempRoot,[StringComparison]::OrdinalIgnoreCase) -and (Split-Path $resolvedBuild -Leaf) -match '^Hamage-build-[a-f0-9]{32}$'){
  Remove-Item -LiteralPath $resolvedBuild -Recurse -Force
 }
}
