param([switch]$SkipNative)
$ErrorActionPreference='Stop'
$Root=Split-Path -Parent $PSScriptRoot
$py=Join-Path $Root '.venv/Scripts/python.exe'
$vswhere="${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs=(& $vswhere -latest -products * -property installationPath).Trim()
foreach($line in (cmd /c "`"$vs\VC\Auxiliary\Build\vcvars64.bat`" >nul 2>&1 && set")){if($line -match '^([^=]+)=(.*)$'){Set-Item "env:$($matches[1])" $matches[2]}}
Set-Location $PSScriptRoot
if(-not $SkipNative){
 cmake -S . -B build-native -G Ninja "-DCMAKE_MAKE_PROGRAM=$Root/.venv/Scripts/ninja.exe" "-DPython_EXECUTABLE=$py" -DCMAKE_BUILD_TYPE=Release
 if($LASTEXITCODE -ne 0){throw 'Error al configurar motor'}
 cmake --build build-native -j 2
 if($LASTEXITCODE -ne 0){throw 'Error al compilar motor'}
}
$env:PYTHONPATH=$PSScriptRoot
& $py -m pytest tests -q
if($LASTEXITCODE -ne 0){throw 'Pruebas fallidas; no publicar'}
& $py -m PyInstaller --noconfirm --clean --windowed --onedir --name CantoriaApp --paths $PSScriptRoot --collect-submodules cantoria --distpath "$Root/.cache/cantoria-dist" --workpath "$Root/.cache/cantoria-build" --specpath "$Root/.cache/cantoria-spec" run.py
if($LASTEXITCODE -ne 0){throw 'Error al empaquetar aplicación'}
$destination=Join-Path $Root 'Programs/Cantoria-0.3.0'
if(Test-Path $destination){throw 'Destino existente. Versiona antes de reemplazar.'}
Copy-Item -LiteralPath "$Root/.cache/cantoria-dist/CantoriaApp" -Destination $destination -Recurse
Copy-Item "$Root/LICENSE","$Root/THIRD_PARTY_NOTICES.md" -Destination $destination
& cl.exe /nologo /std:c++20 /O2 /MT /EHsc native/launcher.cpp /Fe:"$Root/.cache/Cantoria.exe" /Fo:"$Root/.cache/cantoria-launcher.obj" /link /SUBSYSTEM:WINDOWS user32.lib
if($LASTEXITCODE -ne 0){throw 'Error al compilar launcher'}
$stamp=Get-Date -Format yyyyMMdd-HHmmss
foreach($name in @('Cantoria.exe','TrainingM.exe','Vocalis.exe','AFHub.exe')){
 if(Test-Path "$Root/$name"){Copy-Item -LiteralPath "$Root/$name" -Destination "$Root/logs/cantoria/$name.$stamp.before"}
 Copy-Item -LiteralPath "$Root/.cache/Cantoria.exe" -Destination "$Root/$name"
}
$iscc=Join-Path $env:LOCALAPPDATA 'Programs/Inno Setup 6/ISCC.exe'
& $iscc installer.iss
if($LASTEXITCODE -ne 0){throw 'Error al crear instalador'}
