param([string]$CheckName='cantoria-install-check')
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$target=[IO.Path]::GetFullPath((Join-Path (Join-Path $root '.cache') $CheckName))
$allowed=[IO.Path]::GetFullPath((Join-Path $root '.cache'))+[IO.Path]::DirectorySeparatorChar
if(-not $target.StartsWith($allowed,[StringComparison]::OrdinalIgnoreCase)){throw 'Destino de prueba fuera del workspace'}
if(Test-Path $target){throw 'La prueba necesita un destino nuevo; conservar el anterior antes de repetir'}
$before=(Get-FileHash "$root/EXE/AllForOne.exe").Hash
$p=Start-Process -FilePath "$root/release/Cantoria-0.2.0-Setup.exe" -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',"/DIR=$target","/LOG=$root/logs/cantoria/install.log") -WindowStyle Hidden -PassThru
if(-not $p.WaitForExit(60000)){throw 'Instalación excedió tiempo esperado'}
if($p.ExitCode -ne 0){throw "Instalador código $($p.ExitCode)"}
$env:CANTORIA_DATA=Join-Path $target 'user-data'
foreach($entry in @('Cantoria.exe','TrainingM.exe','Vocalis.exe','AFHub.exe')){
 $p=Start-Process -FilePath (Join-Path $target $entry) -ArgumentList '--smoke-test' -WindowStyle Hidden -PassThru
 if(-not $p.WaitForExit(30000)){throw "$entry no termina"}
 if($p.ExitCode -ne 0){throw "$entry código $($p.ExitCode)"}
}
if(-not(Test-Path "$target/user-data/perfil.sqlite3")){throw 'Falta perfil SQLite de la aplicación instalada'}
Set-Content -LiteralPath "$target/user-data/conservar.txt" -Value 'Datos que la desinstalación debe conservar'
$p=Start-Process -FilePath "$target/unins000.exe" -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',"/LOG=$root/logs/cantoria/uninstall.log" -WindowStyle Hidden -PassThru
if(-not $p.WaitForExit(30000)){throw 'Desinstalación excedió tiempo esperado'}
if($p.ExitCode -ne 0){throw "Desinstalador código $($p.ExitCode)"}
if(-not(Test-Path "$target/user-data/conservar.txt")){throw 'Se perdieron datos del usuario'}
if(-not(Test-Path "$target/user-data/perfil.sqlite3")){throw 'Se perdió el perfil'}
if(Test-Path "$target/Cantoria.exe"){throw 'No se retiró el ejecutable instalado'}
$after=(Get-FileHash "$root/EXE/AllForOne.exe").Hash
if($before -ne $after){throw 'Cambió el DAW'}
"Instalación, cuatro entradas y desinstalación correctas. Perfil y datos conservados. SHA256 AFO: $after"
