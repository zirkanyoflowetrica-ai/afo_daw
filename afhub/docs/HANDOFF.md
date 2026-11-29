# HUB-01 · Relevo · 29-11-2026

## Alcance entregado

AF Hub independiente con dos tarjetas, Cantoria y AFO, detección de instalaciones existentes, vínculo manual, instalación offline de paquetes incluidos y apertura. Runtime `Programs/AFHub-0.4.0`, catálogo `HubCatalog`, paquetes `HubPackages`. El nuevo AFHub.exe reemplaza solo el launcher anterior, con copia en logs/afhub. Cantoria y AFO conservan sus ejecutables.

Se actualizaron únicamente las líneas de empaquetado de Cantoria que reemplazaban/distribuían AFHub.exe: las próximas compilaciones de Cantoria ya no sobrescriben el Hub independiente. Los instaladores antiguos ya generados siguen teniendo su comportamiento histórico; utilizar la distribución nueva de AF Hub para este flujo.

Interfaz Qt Widgets con carbón, lima y lila, acciones principales Instalar/Abrir, etiquetas basadas en existencia real y fases de instalación. El instalador Inno Setup es moderno, tiene icono AF y panel gráfico propios, bienvenida y finalización en español, instalación por usuario y acceso de escritorio opcional. La bienvenida fue abierta y revisada visualmente en Windows; no se trata de una imagen ficticia de un instalador.

## Implementación

La instalación valida SHA-256 del ZIP contra el catálogo, comprueba rutas/nombres/duplicados/enlaces y espacio, extrae a una carpeta temporal de la biblioteca y entrega los archivos a RuntimeStore. RuntimeStore reutiliza exclusión y escritura durable del registro del PackageStore existente, con verificación individual de archivos y activación de una carpeta versionada nueva. Las versiones previas quedan conservadas. La carpeta temporal creada por esa operación se limpia sin tocar fuentes ni datos externos.

El PackageStore histórico restringía los nombres a tokens que no admiten `_internal`; se implementó un adaptador local, sin relajar globalmente su contrato ni tocar los archivos pendientes ECO. El registro administrado se separa de `app/af_hub` histórico. No se ejecutan instaladores externos para instalar las apps y no se cambian sus claves de desinstalación de Windows.

Cantoria del paquete: runtime 0.3.0 actual, sin datos de usuario. AFO del paquete: ZIP local 0.3.0 ya existente, sin datos ni modelos descargados. El Hub no certifica ni repara los defectos funcionales heredados del DAW.

## Pruebas observadas

- 15 pruebas unitarias: instalación/verificación, conservación de versión y datos, paquete dañado sin sustituir activo, rutas inseguras, detección de instalación externa conservada, vínculo y argumento de lanzamiento.
- Instalación real aislada de Cantoria: 23.14 s en esta ejecución, verificación completa y `--smoke-test` empaquetado con código 0.
- Instalación real aislada de AllForOne: 161.67 s en esta ejecución, verificación completa y `--help` con código 0. Además se inició su GUI real desde la biblioteca administrada, se observó «Sin título — AllForOne 0.3.0», ventana respondiendo, motor JUCE/audio inicializado y biblioteca de proyectos vacía del perfil de prueba. Se cerró esa sesión con Alt+F4. No se abrió un proyecto del usuario ni se ejecutó homologación completa del DAW.
- Instalador AF Hub: instalación silenciosa en .cache/afhub-install-check, arranque de AFHub.exe empaquetado y captura de su ventana, desinstalación con código 0, archivo de datos de biblioteca conservado y DAW original sin cambios.
- SHA-256 del DAW original antes/después: `2F42C35F8D042243F4EBA5ABF639942D93512F9AFFF223CE324B0619A5491066`.
- Capturas revisadas de AF Hub a 1180×800 y 980×720; estados programas existentes y disponibles. Vista del asistente de instalación revisada mediante captura real de Windows. Evidencias en logs/afhub y outputs/AF-Hub del chat.

## Límites y siguientes lotes

No hay servidor, cuenta, suscripción, actualización remota, firma digital, desinstalación de apps desde el Hub ni comprobación automática de todas las funciones del DAW. El instalador completo ocupa unos 473 MB porque contiene los dos programas y el runtime del launcher. La actualización de productos se prepara cambiando paquetes/versiones y recompilando el catálogo; no presentar «Actualizar estado» como descarga de versiones. Falta diseñar recuperación de bloqueos tras terminación abrupta y gestión común de modelos entre versiones administradas.

No alterar cambios previos de AFO/ECO. El commit HUB-01 incluye solo afhub/ y las dos líneas propias de empaquetado de Cantoria. Apéndices Documentation/ y tablero se conservan locales. No se ha contactado ni ejecutado Claude.

## HUB-02 · Revisión de la integración · 29-11-2026 (Claude)

Corregido: actualización por tarjeta, modelos de IA compartidos (`AFO_*_MODELS`), bloqueo de una instalación cortada, versión inventada en instalaciones externas, versiones fijas en `prepare_packages.py`, y botones encimados a 980×720 (captura con biblioteca de prueba). 5 pruebas nuevas.

Pendiente: los paquetes de `HubPackages` (27-11) no contienen H1, H2 ni este lote; hay que reempaquetar. No hay desinstalación ni limpieza de versiones antiguas. `AFHub-0.4.0` está fijo en launcher, package e installer. Siguen dos lanzadores (`app/af_hub`, ECO-02 abierto, y `afhub/`): decidir cuál queda.
