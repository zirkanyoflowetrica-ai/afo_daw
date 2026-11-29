# AF Hub 0.4.0

Biblioteca nativa de escritorio para instalar y abrir Cantoria y AllForOne. Instalador completo offline: `release/AFHub-0.4.0-Setup.exe`, 472931073 bytes (aprox. 473 MB). Incluye ambos paquetes; los programas se instalan después desde el Hub, según elección del usuario. No hay servidor ni descargas remotas simuladas.

En el workspace: `E:/AFO/AFHub.exe`. Al instalar, la ubicación predeterminada es `%LOCALAPPDATA%/Programs/AF Hub`. El asistente tiene identidad visual AF, bienvenida en español, icono propio y acceso directo opcional en escritorio.

## Uso

- **Instalar:** verifica el paquete incluido, prepara los archivos, verifica su contenido y activa una instalación nueva. El progreso indica fases reales; no inventa porcentajes.
- **Abrir:** inicia el programa detectado o instalado. Los existentes se conservan y se pueden vincular con Localizar una instalación.
- **Actualizar a X:** aparece si el paquete incluido es distinto del instalado (compara su SHA-256). Instala al lado y conserva la versión anterior.
- **Actualizar estado:** vuelve a comprobar la biblioteca. No significa actualización de software por Internet.
- **Carpeta de programas:** abre la ubicación de las instalaciones administradas.

La biblioteca, ubicaciones y programas administrados viven en `%LOCALAPPDATA%/AFHub` (sobrescribible con `AFHUB_DATA` para pruebas). Los datos de AFO administrado usan `UserData/AllForOne` mediante `AFO_DATA_DIR`; Cantoria conserva su perfil local habitual. Los modelos de IA son comunes a todas las versiones de AllForOne: los de una instalación existente, o `Models/` de la biblioteca. Una instalación cortada no bloquea la siguiente. Desinstalar el Hub no elimina estos programas ni datos. Instalar no reemplaza el DAW existente en E:/AFO/EXE.

## Construcción

1. `prepare_packages.py` prepara la Cantoria más nueva de `Programs/Cantoria-*` y el AllForOne más nuevo de `release/AllForOne-*-win64.zip`, excluido ya de datos/modelos. Las carpetas de preparación deben ser nuevas; conservar/versionar las existentes antes de repetir.
2. `package.ps1` genera identidad visual, ejecuta pruebas, empaqueta Qt/Python, compila el acceso C++20 con icono y crea el instalador Inno Setup. Requiere el entorno y dependencias de AFO existentes.
3. `verify_library.py` instala ambos paquetes en una biblioteca aislada y verifica sus hashes. `verify_visual.py` captura los estados existente/disponible. `verify_installer.ps1` comprueba instalación y desinstalación aisladas del launcher.

Se reutilizan bloqueo y guardado atómico del PackageStore de `app/af_hub/packages.py`. `RuntimeStore` adapta validación de rutas para nombres legítimos de runtimes, como `_internal`, sin modificar el componente histórico. Paquetes con rutas fuera del destino, enlaces o duplicados ambiguos se rechazan; una instalación fallida no cambia la versión activa. Los hashes comprueban integridad contra el catálogo incluido, no constituyen firma del editor.

Ver [relevo y evidencia](docs/HANDOFF.md).
