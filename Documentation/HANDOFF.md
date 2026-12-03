# Relevo Claude ⇄ Codex
Fecha: 28-11-2026. Agente saliente: Codex. Tarea ECO-01 en docs/TAREAS.md; implementación confirmada en c9b3691.

Leer AGENTS.md, este archivo y el tablero. No asumir que el producto está acabado. No tocar ni confirmar cambios previos de H1-H6. main ya estaba sucio; ver logs/ecosystem/git-before.txt y existing-changes.patch.

Implementado: teoría/progreso AFCore; 21 ejercicios Training M con 12 notas reproducidas por el motor nativo; panel AF Hub y CLI de instalación local versionada con hashes y reparación; documentación en español.

Siguiente lote: cerrar autoprueba de AFO sin mezclar reparaciones con ECO-01; añadir selección aleatoria y paleta editable al nota-color; extraer adaptador de audio hacia AFCore con pruebas de afinación/tiempo; completar Hub con manifiestos autenticados, dependencias, recuperación y espacio disponible antes de admitir paquetes remotos. Reclamar archivos en el tablero antes de editar.

Bloqueos heredados: grabación/stems/congelación en autoprueba anterior, UMC22 sin medición física, master del tutorial y sonoridad; no se consideran reparados. Leer docs/ESTADO_ACTUAL.md para detalle. No se ha contactado ni ejecutado Claude.

Revisar TESTING.md para resultados actuales. ECO-01 cerrado como lote inicial con commit c9b3691 y verificaciones registradas. Las fases posteriores permanecen pendientes. No incluir cambios ajenos al preparar commit.

Resultado nuevo: autoprueba AFO ejecutada, código 1; fallo de distribución del mezclador (tiras cortadas), no se tocó su QML. Ventanas nuevas cargadas y revisadas en captura. Priorizar diagnóstico del tamaño/scroll del mezclador en una tarea propia H antes de homologación final.

## Relevo ECO-02 (prioridad vigente)
El usuario exige ejecutables y ejecución real, con prioridad Training M; rechazó su apariencia inicial por no ofrecer una experiencia tipo Yousician. Se implementó una academia visual y se construyeron/ejecutaron TrainingM.exe, AFHub.exe y su instalador. Los BAT de ECO-01 se retiraron.
Leer TESTING, CHANGELOG y el código actualizado antes de continuar. No considerar terminada toda la lista: faltan cursos completos, captura/evaluación vocal física, MIDI instrumental externo integrado, enseñanza instrumental completa, evaluación rítmica de audio, medición avanzada técnica, proyectos editables de ida/vuelta, firmas/descargas remotas y homologación AFO. La entrada actual enumera inputs=[]; se solicitó al usuario conectar micrófono/UMC22 o continuar con archivos. AFO tiene fallos actuales de autoprueba (no sustituir por un resultado anterior).
La revisión original dirty de AFO está conservada. No confirmar archivos completos de AFO ni docs/TAREAS.md: preparar solo los fragmentos propios.

## ECO-03 · Voz interactiva
El usuario pidió una experiencia que permita escoger una entrada, escuchar y cantar frases con devolución visual. El modo Voz sustituye el flujo de archivo para esta práctica. Falta validar micrófono físico en Windows, que solo expuso la salida del televisor, y ampliar currículo vocal. No cambiar configuraciones del sistema para forzar un resultado.

## VOZ-01 · 29-11-2026 · Cantoria
Training M y Vocalis se fusionan por petición del usuario en Cantoria, academia independiente dedicada exclusivamente a voz y canto. Se retiran de la aplicación activa las otras disciplinas. AllForOne DAW se conserva. Implementación y relevo: cantoria/README.md y cantoria/docs/HANDOFF.md. Launchers Cantoria.exe, TrainingM.exe y Vocalis.exe abren una sola academia; AFHub.exe ofrece Cantoria y AllForOne. Datos/código históricos y runtime AFRuntime conservados como respaldo. Primera entrega 0.1.0, no academia completa.

## VOZ-02 · Cantoria 0.1.1 · 29-11-2026
Archivo vocal real: 3 regiones de actividad (00:20.68–01:24.36, 02:06.36–02:49.72, 02:51.36–03:01.76), 5426 ventanas / 1241 con altura. Se corrige rechazo WAV float64 y la apertura ASIO con cero canales solicitados. ASIO ahora abre 1 entrada; las pruebas recibieron silencio digital. Configuración FL Studio ASIO/canal 1 guardada; archivo recordado, selector de regiones y curva visible en laboratorio. 29 pruebas propias correctas. Relevo completo: cantoria/docs/VOICE_FILE_CHECK.md. No se convirtió el archivo en resultados ficticios de micrófono ni se modificó el original.

## UX-01 · Cantoria 0.2.0 · 29-11-2026
Se organiza y muestra una propuesta visual antes de implementar. Nueva experiencia nativa: Inicio, Aprender, Canciones, Mi voz y Progreso; práctica Escuchar→Cantar→Revisar; personalización y configuración avanzada apartadas del flujo inicial. Notas con nombres, curva real, mensajes comprensibles y recuperación sin señal sin puntuación. Se conservan los 24 módulos, grabación, MIDI, análisis del archivo real y datos. 30 pruebas pasan; recorrido y capturas normal/mínimo, contraste mínimo 6.80:1. Relevo: cantoria/docs/UX_HANDOFF.md; diseño previo: cantoria/docs/DISENO_EXPERIENCIA.md. El micrófono físico y los cursos completos continúan pendientes de validación/desarrollo.

## EX-01 · Cantoria 0.3.0 · Ejercicios y Libre
Ejercicios incorpora 15 escalas/modos y 9 patrones predeterminados, editor de notas/silencios/duraciones con deshacer, vista previa, guardado/carga SQLite y exportación MIDI. Tercera opción Libre para canción propia: guías de escala y posición de voz en directo, sin melodía obligatoria ni puntuación; toma local al detener. Presentación revisada normal/mínimo con desplazamiento cuando hace falta. 194 pruebas pasan; comprobación ASIO real recibe silencio sin inventar curva ni puntos. Detalles y relevo: cantoria/docs/EXERCISES_HANDOFF.md. Versiones anteriores y DAW conservados.

## HUB-01 · AF Hub 0.4.0 · 29-11-2026
Launcher independiente renovado, dos tarjetas con estados reales Instalar/Abrir, detección de programas existentes y vínculo manual. Instalación offline de Cantoria/AFO con paquetes incluidos, hashes, aislamiento y activación de versiones. Instalador con identidad AF propia, asistente español y accesos directos. 15 pruebas unitarias y pruebas reales de instalación/verificación de ambos programas; Cantoria empaquetado abre, AFO abre su GUI real con perfil de prueba. Instalación/apertura/desinstalación de AF Hub verificadas, datos y DAW original conservados. Paquete completo ~473 MB; sin servidor ni actualización remota ficticia. Empaquetado futuro de Cantoria deja de reemplazar AFHub.exe. Relevo: afhub/docs/HANDOFF.md.
## 29-11-2026 · Claude · PRO-01 cerrado
Siguiente: paquete nuevo (EXE y HubPackages son del 27-11), y en las instrumentales dar a «Platos» y «Otros» un tipo propio en la mezcla automática (hoy entran como Otro).

## 29-11-2026 · Claude · FX-01 cerrado
Siguiente: empaquetar 0.4.0 + Hub 0.5.0; luego los 13 módulos sin construir (docs/BIBLIOTECA_NATIVA.md) y unificar los dos lanzadores del Hub (ECO-02).

## 29-11-2026 · Claude · FX-02 cerrado
Biblioteca 96 de 96. Siguiente: instalar el paquete y lo que pide Documentation/ALFA_1_0.md.

## 29-11-2026 · Claude · PKG-02 y ALFA-01 cerrados
Paquete 0.4.0 + Hub 0.5.0 hechos e instalados en E:/AFO (datos, modelos, temas y scripts conservados; el 0.3.0 quedó en
EXE_anterior_20261129_2124). Siguiente: Documentation/ALFA_1_0.md, punto 1 (autoguardado y prueba de ida y vuelta).

## 29-11-2026 · Claude · ALFA-02 y ALFA-04 cerrados
Siguiente: ALFA_1_0.md punto 7 (proyecto que lleva sus audios). Toda edición nueva debe pasar por `markDirty` para entrar en
el historial; si guarda un campo nuevo, `history.py` (FIELDS/NAMES) y `state/History.qml` deben saber aplicarlo.

## 29-11-2026 · Claude · ALFA-07 y ALFA-15 cerrados; ALFA-06 a falta de la hora
`python tools/aguante.py --minutos 60 --veces 50` es la prueba de aguante. La latencia se mide en la interfaz pero falta
hacerlo con el equipo del usuario (aquí la salida es una SMART TV sin entradas). Listas nuevas en Arreglo/Mezclador: usar
`KeyedModel` y `root.shown`, no `studio.tracks`. El catálogo de efectos se lee una vez (`EngineHost.effect_catalog`).

## 30-11-2026 · Claude · alpha 1.0: queda lo que solo puede hacer una persona
Hecho y probado todo lo programable de `ALFA_1_0.md`. Falta: medir la latencia con la UMC22 (Audio › Medir latencia), probar el
instalador en un Windows limpio, y la escucha humana (punto 3), lo último, con Navegador › Tutorial. Los atajos propios van en
`diseno_nativo.json` (`keys`); toda tecla nueva de la interfaz necesita `win.std("id")` en su `Shortcut`.

## 30-11-2026 · Claude · ALFA-06 cerrado
Abrir 64 pistas baja de 14 a 5 s: las fichas de mezcla se avisan una vez al acabar de abrir. Quien añada algo que cambie
`mixer.items` durante la carga debe hacerlo con `touch()`, no asignando la lista. Siguiente: lo que queda es de una persona.

## 30-11-2026 · Claude · PKG-04: Windows limpio cerrado
Bloqueo 5 de ALFA_1_0 hecho. Versión 27a736b instalada en E:\AFO, 114 archivos de datos intactos, abre y cierra bien. Si JUCE cambia,
`cmake/deps.cmake` para la configuración y avisa. Quedan 3 (escucha humana, al final), 4 (UMC22 y MPK mini físicos) y 8 (etiqueta).

## 01-12-2026 · Claude · AFI-01 cerrado
Afinador como efecto de la cadena. Siguiente, pedido por el usuario: género, compresión paralela, masters por plataforma, Ableton, nube,
web; y después, limpiar el PC e instalar desde cero (borrar solo con su sí explícito).

## 01-12-2026 · Claude · INI-01 y COL-01 cerrados; lote de mezcla con IA en marcha
Análisis en `MEZCLA_IA.md`. Siguiente: GEN-01 género, PAR-01 paralela, MAS-01 bus y masters, Ableton, nube, diseño final (temas = color
y parallax), web (penúltimo) y limpieza con instalación desde cero (último, con confirmación).

## 01-12-2026 · Claude · GEN-01 y PAR-01 cerrados
Siguiente: MAS-01 (bus de mezcla en el motor, id de cadena 900000, y masters por plataforma).

## 01-12-2026 · Claude · MAS-01 cerrado
Siguiente: ABL-01 (Ableton: abrir y exportar; módulos `ableton_*.py` escritos, falta conectarlos y probarlos).

## 01-12-2026 · Claude · ABL-01 y NUB-01 cerrados
Siguiente: ASP-01 (aspecto). Después la página web y, lo último, limpiar el PC e instalar de cero con confirmación. Pendiente de alguien con Ableton
Live: abrir un proyecto exportado.

## 01-12-2026 · Claude · ASP-01 cerrado
Siguiente: WEB-01 (página web, penúltimo; publicar necesita el visto bueno). Lo último, limpiar el PC e instalar de cero con confirmación.

## 01-12-2026 · Claude · WEB-01 hecha, sin publicar
Siguiente: instalador nuevo y, con confirmación de qué se borra, limpiar el PC e instalar de cero. Publicar: orden en `docs/LANZAMIENTO.md`.

## 01-12-2026 · Claude · Instalador nuevo listo
Falta, con confirmación: limpiar e instalar de cero, subir los commits y publicar. La escucha humana va lo último.

## 01-12-2026 · Claude · Instalado de cero
El usuario prueba el programa recién instalado. Sus datos y modelos están en `E:/AFO_copia_datos` (devolver con Move-Item a `E:/AFO/EXE`).
Pendiente su visto bueno: subir los commits y publicar. El acceso «AF Hub» del escritorio es el de Training M 0.2.1 (no se tocó).

## 01-12-2026 · Claude · Datos devueltos
`datos` (114 archivos, 1,3 GB) y `modelos` (8 archivos, 12 GB) vuelven a `E:/AFO/EXE` con los mismos archivos y bytes; el paquete Calidad
está completo y la canción del usuario se encuentra. En `E:/AFO_copia_datos` quedan `prueba_cancion` y los restos de la autoprueba.

## 01-12-2026 · FIX-MENU
Los menús desplegables salían sin texto en 0.4.0 (relleno del estilo en filas de 22 px). Arreglado en Select.qml, con prueba en tests/test_menus.py, y copiado al programa instalado. El instalador 0.4.0 de release/ todavía lleva el fallo: hay que reempaquetar antes de subir la release (0.4.1) o subirlo sabiendo el fallo.

## 01-12-2026 · FIX-HUB-DATOS
Hay dos AllForOne 0.4.0 en el equipo: E:/AFO/EXE (la buena, con canciones y 12 GB de modelos) y la que instaló el Hub en AppData/Local/AFHub/Apps (837 MB, datos y modelos vacíos, menús sin el arreglo). Abrir desde el menú Inicio › AllForOne. Siguiente: 0.4.1 con FIX-MENU y FIX-HUB-DATOS, reinstalar (vuelve la entrada del registro) y, con permiso, retirar la copia del Hub.

## 01-12-2026 · PKG-06
Instalados AllForOne 0.4.1 (E:\AFO\EXE) y AF Hub 0.5.1. Notas de la release: release/NOTAS_v0.4.1-beta.md (no versionado). Pendiente con permiso: etiqueta v0.4.1-beta y subir commits; retirar del Hub la copia administrada allforone-0.4.0 (837 MB) o actualizarla desde el Hub; la copia 0.5.0 del Hub sigue en Programs/AFHub-0.5.0 dentro de su carpeta.

- PKG-06: con permiso del usuario se borró la copia AllForOne 0.4.0 gestionada por el Hub (AFHub/Apps/allforone-0.4.0-staging-mmyws6uy, 828 MB, sin enlaces ni procesos) y su entrada en installed.json (copia: installed.antes_de_quitar_0.4.0.json). Comprobado desde una terminal real: el Hub abre E:/AFO/EXE/AllForOne.exe con datos y modelos de E:/AFO/EXE.

## REV · 02-12-2026 · Claude
Hecho: REV-01 desplazamiento (PanWheel/ViewBar), REV-02 titileo de efectos y barra de estado, REV-05 ícono nuevo, REV-06 decisión de lenguajes.
Copiado a E:\AFO\EXE\allforone\qml (el programa instalado ya los usa al abrir); el ícono del .exe y del acceso directo cambia al reempaquetar.
Siguiente: REV-03 plantillas de proyecto; REV-04 revisión a fondo con tools/revisar_interfaz.py extendido a cada módulo. Esperan al usuario: REV-07, REV-08, REV-09.

## REV-03 · 02-12-2026 · Claude
Hecho: plantillas de proyecto (plantillas.py, TemplateBox.qml, Archivo › Nuevo desde plantilla / Guardar como plantilla, botón Plantillas en Inicio). Viven en templates/<nombre>/ junto a los temas.
No copiado al instalado: necesita las órdenes nuevas de Python, así que llega al reempaquetar (con permiso).
Siguiente: REV-04 revisión a fondo. Sin investigar: aviso «afo_audio: efecto inexistente 233» al abrir una plantilla en una canción nueva.

## REV-03 instalado · 02-12-2026 · Claude
E:\AFO\EXE ya tiene las plantillas (versión 0.4.1 reempaquetada; release/ del worktree tiene ZIP y Setup nuevos, sin publicar). Nuevo en el tablero: REV-10 (con ASIO4ALL a 8000 Hz la grabación no deja archivo).
Siguiente: REV-04 revisión a fondo.

## REV-04 · 02-12-2026 · Claude · revisión para una persona (primer grupo hecho)
- tools/recorrido_interfaz.py recorre el programa real y mide lo que se ve; ver su cabecera para opciones (--size, --tema, --solo).
- Hechas REV-04a–f (tablero). Siguen: REV-04g (Mezclador/Efectos apretados a 720 px de alto con el Editor abierto), REV-04h (aviso
  «efecto inexistente»), recorrido con teclado (Tab) y en los temas Claro y Grafito, y a 1920×1080.
- Nada empaquetado ni instalado en E:\AFO\EXE todavía; commits sin subir.

## REV-04 · 02-12-2026 · Claude · Mezclador a 720 px y teclado
- Hechas REV-04g (Editor plegado solo en el Mezclador con la ventana baja), 04j (Tab desplaza hasta el control; S/M del Inspector
  dentro de su caja), 04k (Ctrl+Tab entre zonas), 04l (la herramienta no cerraba bien el aviso; Claro repetido sin fallos).
- Nada subido ni empaquetado; E:\AFO\EXE sigue en REV-03.
Siguiente: REV-04 a 1920×1080 y reempaquetar con OK. Esperan al usuario: REV-07, REV-08, REV-09; REV-10 (ASIO4ALL 8000 Hz).

## REV-04 terminada · 02-12-2026 · Claude
- REV-04m: pasada a 1920×1080 (33 pantallas, teclado y ventanas) sin fallos tras arreglar Archivos, la etiqueta de tipo de la tira y VU.
- Nada subido ni empaquetado; E:\AFO\EXE sigue en REV-03.
Siguiente: reempaquetar con OK. Esperan al usuario: REV-07, REV-08, REV-09; REV-10 (ASIO4ALL 8000 Hz).

## REV-04 instalado · 02-12-2026 · Claude
- Empaquetado 89/89 e instalado en E:\AFO\EXE; autoprueba del instalado sin fallos (223 ok). Datos del usuario intactos.
- Commits sin subir (REV-08 espera OK): 7211823…93c2e3f y este.
- Siguiente: lo que diga el usuario sobre REV-07/08/09/10.

## v0.4.1 publicada · 02-12-2026 · Claude
- PR #1 fusionado en main (c64ddca). Versión https://github.com/zirkanyoflowetrica-ai/afo_daw/releases/tag/v0.4.1 (beta): AllForOne-0.4.1-Setup.exe, AllForOne-0.4.1-win64.zip, AFHub-0.5.1-Setup.exe; SHA-256 de GitHub iguales a los locales. Notas: release/NOTAS_v0.4.1.md; script: logs/publicar_041.py (no versionados).
- La etiqueta antigua v0.4.1-beta (cf9d1a9) sigue ahí, sin versión publicada.
- La copia local de main en E:\AFO no se ha tocado.

## REV-10 instalado · 03-12-2026 · Claude
- E:\AFO\EXE lleva REV-10 (aviso de toma sin audio); autoprueba del instalado sin fallos.
- La versión v0.4.1 publicada en GitHub NO lleva REV-10; release/ local sí (archivos distintos a los publicados).

## v0.4.1 actualizada con REV-10 · 03-12-2026 · Claude
- En GitHub, AllForOne-0.4.1-Setup.exe (a6cdbfb7…) y AllForOne-0.4.1-win64.zip (9c823aa8…) son ya los de REV-10; AF Hub sin cambios. Notas con la línea de REV-10 y el código fuente: etiqueta v0.4.1 + commit dfb0baa de main. Script: logs/actualizar_041.py.
