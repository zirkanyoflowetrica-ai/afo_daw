$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$py=Join-Path $root '.venv/Scripts/python.exe'
Set-Location $PSScriptRoot
& $py create_branding.py
if($LASTEXITCODE -ne 0){throw 'Falló la identidad visual'}
$env:PYTHONPATH="$PSScriptRoot;$root/app"
& $py -m pytest tests -q
if($LASTEXITCODE -ne 0){throw 'Pruebas del launcher fallidas'}
& $py -m PyInstaller --noconfirm --clean --windowed --onedir --name AFHubApp --paths $PSScriptRoot --paths "$root/app" --collect-submodules afhub --hidden-import af_hub.packages --icon "$PSScriptRoot/assets/AFHub.ico" --distpath "$root/.cache/afhub-dist" --workpath "$root/.cache/afhub-build" --specpath "$root/.cache/afhub-spec" run.py
if($LASTEXITCODE -ne 0){throw 'Falló empaquetado de AF Hub'}
$destination=Join-Path $root 'Programs/AFHub-0.5.1'
if(Test-Path $destination){throw 'Destino existente. Conservar y versionar antes de reemplazar.'}
Copy-Item -LiteralPath "$root/.cache/afhub-dist/AFHubApp" -Destination $destination -Recurse
$vswhere="${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs=(& $vswhere -latest -products * -property installationPath).Trim()
foreach($line in (cmd /c "`"$vs\VC\Auxiliary\Build\vcvars64.bat`" >nul 2>&1 && set")){if($line -match '^([^=]+)=(.*)$'){Set-Item "env:$($matches[1])" $matches[2]}}
& rc.exe /nologo /fo "$root/.cache/afhub-launcher.res" launcher.rc
if($LASTEXITCODE -ne 0){throw 'Falló el icono nativo'}
& cl.exe /nologo /std:c++20 /O2 /MT /EHsc launcher.cpp "$root/.cache/afhub-launcher.res" /Fe:"$root/.cache/AFHub.exe" /Fo:"$root/.cache/afhub-launcher.obj" /link /SUBSYSTEM:WINDOWS user32.lib
if($LASTEXITCODE -ne 0){throw 'Falló el acceso de AF Hub'}
if(Test-Path "$root/AFHub.exe"){New-Item -ItemType Directory -Force "$root/logs/afhub"|Out-Null;Copy-Item -LiteralPath "$root/AFHub.exe" -Destination "$root/logs/afhub/AFHub.exe.$(Get-Date -Format yyyyMMdd-HHmmss).before"}
Copy-Item -LiteralPath "$root/.cache/AFHub.exe" -Destination "$root/AFHub.exe"
Copy-Item -LiteralPath 'assets/AFHub.ico' -Destination "$root/HubCatalog/AFHub.ico"
Copy-Item "$root/LICENSE","$root/THIRD_PARTY_NOTICES.md" -Destination $destination
if(-not(Test-Path "$root/HubCatalog/catalog.json")){throw 'Falta preparar los paquetes y el catálogo'}
& "$env:LOCALAPPDATA/Programs/Inno Setup 6/ISCC.exe" installer.iss
if($LASTEXITCODE -ne 0){throw 'Falló el instalador AF Hub'}
