param([int]$Jobs=2)
$ErrorActionPreference='Stop'
$Root=Split-Path -Parent $PSScriptRoot
Set-Location $Root
New-Item -ItemType Directory -Force logs/ecosystem/revision3 | Out-Null
$env:PYTHONPATH=Join-Path $Root 'app'
$env:PYTHONIOENCODING='utf-8'
$env:NUITKA_CACHE_DIR=Join-Path $Root '.cache/nuitka'
$vswhere="${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs=(& $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath).Trim()
foreach($line in (cmd /c "`"$vs\VC\Auxiliary\Build\vcvars64.bat`" >nul 2>&1 && set")) {if($line -match '^([^=]+)=(.*)$'){Set-Item "env:$($matches[1])" $matches[2]}}
$py=Join-Path $Root '.venv/Scripts/python.exe'
$nargs=@('-m','nuitka','--mode=standalone','--lto=no',"--jobs=$Jobs",'--assume-yes-for-downloads','--enable-plugin=pyside6','--include-qt-plugins=qml',
 '--include-package=training_m','--include-package=af_hub','--include-package=afcore','--include-module=allforone.engine_host','--include-module=allforone.project',
 "--include-data-dir=$Root/app/training_m=training_m", "--include-data-dir=$Root/app/af_hub=af_hub",
 "--include-data-dir=$Root/app/allforone/qml/assets/fonts=allforone/qml/assets/fonts",
 '--nofollow-import-to=PySide6.QtWebEngineCore,PySide6.QtWebEngineWidgets,PySide6.QtWebEngineQuick,PySide6.QtWebChannel',
 '--windows-console-mode=disable','--output-filename=AFEcosystem.exe','--output-dir=.cache/ecosystem-build',
 '--report=logs/ecosystem/revision3/nuitka.xml','--company-name=AllForOne','--product-name=Training M y AF Hub',
 '--file-version=0.2.1.0','--product-version=0.2.1.0','app/AFEcosystem.py')
& $py @nargs
if($LASTEXITCODE -ne 0){throw 'Falló la compilación del ecosistema'}
$destination=Join-Path $Root 'Programs/AFRuntime-0.2.1'
if(Test-Path $destination){throw 'La distribución de destino ya existe; conservarla y versionar antes de reemplazar.'}
New-Item -ItemType Directory -Force (Join-Path $Root 'Programs') | Out-Null
Copy-Item -LiteralPath '.cache/ecosystem-build/AFEcosystem.dist' -Destination $destination -Recurse
& cl.exe /nologo /std:c++17 /O2 /MT /EHsc 'tools/ecosystem_launcher.cpp' /Fe:'.cache/ecosystem-build/TrainingM.exe' /Fo:'.cache/ecosystem-build/launcher.obj' /link /SUBSYSTEM:WINDOWS user32.lib
if($LASTEXITCODE -ne 0){throw 'Falló el launcher nativo'}
foreach($name in @('TrainingM.exe','AFHub.exe','AllForOne.exe')) {
 if(Test-Path $name){Copy-Item -LiteralPath $name -Destination "logs/ecosystem/revision3/$name.before"}
 Copy-Item -LiteralPath '.cache/ecosystem-build/TrainingM.exe' -Destination $name
}
Copy-Item LICENSE,THIRD_PARTY_NOTICES.md -Destination $destination
Write-Host 'Ejecutables creados: TrainingM.exe, AFHub.exe y AllForOne.exe'
