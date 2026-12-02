$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$target=[IO.Path]::GetFullPath((Join-Path $root '.cache/afhub-install-check'))
$allowed=[IO.Path]::GetFullPath((Join-Path $root '.cache'))+[IO.Path]::DirectorySeparatorChar
if(-not $target.StartsWith($allowed,[StringComparison]::OrdinalIgnoreCase)){throw 'Destino fuera del workspace'}
if(Test-Path $target){throw 'Destino existente; conservar antes de repetir'}
$before=(Get-FileHash "$root/EXE/AllForOne.exe").Hash
$p=Start-Process -FilePath "$root/release/AFHub-0.5.1-Setup.exe" -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',"/DIR=$target","/LOG=$root/logs/afhub/install.log" -PassThru -WindowStyle Hidden
if(-not $p.WaitForExit(60000)){throw 'Instalación excedió tiempo esperado'}
if($p.ExitCode -ne 0){throw "Instalador código $($p.ExitCode)"}
$env:AFHUB_DATA=Join-Path $root 'logs/afhub/installed-library'
$p=Start-Process -FilePath "$target/AFHub.exe" -ArgumentList '--smoke-test' -PassThru -WindowStyle Hidden
if(-not $p.WaitForExit(30000)){throw 'Launcher no terminó autoprueba'}
if($p.ExitCode -ne 0){throw "Launcher código $($p.ExitCode)"}
if(-not(Test-Path "$env:AFHUB_DATA/launcher-smoke.png")){throw 'No se capturó el launcher instalado'}
Set-Content -LiteralPath "$env:AFHUB_DATA/conservar.txt" -Value 'Datos de biblioteca a conservar'
$p=Start-Process -FilePath "$target/unins000.exe" -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',"/LOG=$root/logs/afhub/uninstall.log" -PassThru -WindowStyle Hidden
if(-not $p.WaitForExit(30000)){throw 'Desinstalador excedió tiempo esperado'}
if($p.ExitCode -ne 0){throw "Desinstalador código $($p.ExitCode)"}
if(-not(Test-Path "$env:AFHUB_DATA/conservar.txt")){throw 'Se perdieron datos de biblioteca'}
if(Test-Path "$target/AFHub.exe"){throw 'No se retiró el acceso instalado'}
if($before -ne (Get-FileHash "$root/EXE/AllForOne.exe").Hash){throw 'Cambió el DAW existente'}
'Instalación, apertura empaquetada y desinstalación de AF Hub correctas; biblioteca y DAW conservados.'
