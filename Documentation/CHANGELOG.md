# Registro de modificaciones

## ECO-01 · 28-11-2026 · Codex · Lote inicial cerrado en c9b3691
Objetivo: establecer coordinación y primera sección funcional sin alterar los cambios de AFO.
Archivos: app/afcore/*, app/training_m/*, app/af_hub/*, tests/test_ecosystem.py, TrainingM.bat, AFHub.bat, Documentation/*, CLAUDE.md; apéndices en AGENTS.md y docs/TAREAS.md.
Decisiones: ECO-D01 a ECO-D04. Se conserva el diff previo en logs/ecosystem/existing-changes.patch y estado en git-before.txt; los archivos no rastreados originales permanecen en su sitio (el patch no los incluye).
Resultados: consultar TESTING.md para comandos y evidencia. No se modifica ni se empaqueta el DAW. Pendientes: roadmap y handoff.

## ECO-02 · 28-11-2026 · Codex · En curso
Cambios: Training M rediseñado con rutas Piano/Guitarra/Bajo/Voz, biblioteca de nueve introducciones, gimnasio aleatorio de diez familias auditivas, niveles inicial e intermedio para intervalos y acordes, evaluación de notas y tiempos reales, teclados y diapasón interactivos, paleta editable, laboratorio de motivos y exportación WAV/.afo, análisis vocal de archivo y captura por motor existente, progreso y exportación CSV. AFCore incorpora adaptador nativo y rutas. Hub gestiona paquetes por interfaz; no requiere BAT. Launchers C++ y runtime Nuitka compartido; instalador de Training M + AF Hub.
Se corrigió el cálculo de alto de las tiras de AFO, conservando los cambios anteriores y sus copias. AFO sigue con fallos de autoprueba documentados.
Pruebas: 40 + recorrido funcional + ejecutables visibles; detalle en TESTING. El proyecto completo y las academias avanzadas no se marcan terminados.

## ECO-03 · Entrenador vocal
Voz tiene su propia pantalla. Tres frases de cinco a seis notas, transposición, referencia nativa y guía visual de altura. Selección, actualización y prueba de entradas de Windows con medidor. Training M reconoce notas sostenidas y guarda las frases terminadas.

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
## PRO-01 · 29-11-2026 · Claude
Objetivo: el generador trabaja como un productor de samples. Archivos en docs/TAREAS.md; funcionamiento en docs/IA_LOCAL.md.
Decisiones: el tono pedido manda si encaja casi igual que el medido; las pistas separadas sin sonido no se quedan; los coros generados entran como apoyo, no como voz principal; la mezcla automática baja juntas las voces si pasan de +2 dB sobre la música (medido en un proyecto real de 5 voces: de 4,8 a 2,5 dB; en trap, balada, reguetón y rock de prueba no cambia nada).

## FX-01 · 29-11-2026 · Claude
46 efectos nativos nuevos (FxMore.h), pico real en el limitador y navegador en 11 grupos. Homologación de números: Tune AF-63, limitador AF-71 (AF-60 es Tape Stop). UI-01: interfaz redistribuida y paleta fría. No construidos: ver docs/BIBLIOTECA_NATIVA.md.

## FX-02 · 29-11-2026 · Claude
Los 13 módulos que faltaban de la biblioteca (96 de 96): detalle en docs/BIBLIOTECA_NATIVA.md, Hito 7. El audio de un efecto se carga desde su tarjeta; la cadena se desplaza hasta el efecto añadido. AFHub.bat y af_hub.gui abren el Hub de afhub/ (un solo lanzador). Barra única en Tono; transporte y Punch juntos en Grabar.

## PKG-02 y ALFA-01 · 29-11-2026 · Claude
«Pista nueva» sin párrafos cuando faltan los modelos (IaBody). El proyecto guarda velocidad y semitonos de cada clip
(`project.collect`): antes se perdían al guardar. Análisis del alpha en Documentation/ALFA_1_0.md.

## ALFA-02 y ALFA-04 · 29-11-2026 · Claude
Un historial único (`history.py`, `state/History.qml`): Ctrl+Z / Ctrl+Y en todo el programa; cada paso guarda el documento
del proyecto compartiendo lo que no cambia y al deshacer solo se aplica la diferencia. Autoguardado (`recovery.py`): copia
en datos/recuperacion como mucho cada 10 s con cambios sin guardar; Inicio la ofrece si el proceso ya no existe. Descartar
mueve a `.papelera`, no borra. Arreglado de paso: pista de audio sin clips volvía con el audio entero; el bucle no se podía
quitar; proyecto nuevo heredaba bucle, acordes, marcas, tono y techo del anterior.

## ALFA-06, ALFA-07 y ALFA-15 · 29-11-2026 · Claude
**Proyecto que viaja:** Archivo › «Guardar copia con todo…» copia al proyecto todos sus audios (pistas, tomas, clips, samples,
Convolution, Match EQ, Reference) con rutas relativas; al abrir con archivos que faltan, se buscan en una carpeta por nombre y
tamaño; seguir sin ellos no pierde pistas ni efectos (se guardan y vuelven). **.afo:** el instalador registra la extensión; un
segundo doble clic se lo pasa a la ventana abierta. **Carga:** barra de estado con CPU y cortes; Audio › Medir latencia,
Compensar y Quitar corrección. **Rendimiento:** Arreglo y Mezclador ya no rehacen todas las tiras con cada cambio
(`KeyedModel.qml`: de 48 a 3 ms con 24 pistas) ni mientras se abre un proyecto; abrir 64 pistas con 124 efectos, de 128–212 s
a 9 s, sin crecer en memoria.

## ALFA-03, 06, 08, 09, 10, 11, 12, 13, 14, 16, 19 y 20 · 30-11-2026 · Claude
**Una sola línea (ALFA-09):** unida la rama de Codex `codex-instantanea`: carriles del mezclador y del secuenciador, academia,
ecosistema y avisos del motor; la interfaz es la nuestra y lo rechazado sigue en su rama. Al unir se rompió y se arregló:
apagar el Grabador no desarmaba su pista; la voz no se rearmaba al enchufar una entrada ni al apagar el teclado MIDI.
**Tutorial de todo (ALFA-03):** 153 lecciones por capítulos con Muéstrame, Escuchar, Con/Sin efecto, veredicto y lista de
escucha en texto. **Licencias (ALFA-08):** `tools/licencias.py` genera los avisos que viajan con el programa.
**Exportar (ALFA-10):** FLAC, MP3, 16/24/32 bits y tramo. **Compás (ALFA-11):** 2/4 a 7/4. **Salida por pista (ALFA-12).**
**Controles MIDI y atajos (ALFA-13):** aprender perillas sin saltos; Editar › Atajos de teclado… cambia cualquier tecla y
no deja dos órdenes con la misma. La R de grabar, anunciada en el menú, no existía: ya está. **Accesibilidad (ALFA-14):**
nombres para el lector de pantalla y Tab por los controles. **Avisos e informe de fallo (ALFA-16):** solo si se piden.
**Escalas (ALFA-19):** 100, 125, 150 y 200 %. Cabecera sin «Tempo» y «Tono» escritos en ventanas estrechas para que quepa el
compás. **Pruebas en GitHub (ALFA-20):** `.github/workflows/pruebas.yml`.

## ALFA-06 · Abrir proyectos: de 14 s a 5 s · 30-11-2026 · Claude
Desde ALFA-09 hay una ficha de mezcla por pista (antes se descartaban a partir de 30 o si repetían archivo) y cada alta rehacía la
lista entera de Audios: abrir 64 pistas tardaba 13-17 s y crecía 1 GB. Ahora se avisa una vez al acabar de abrir, la lista solo
rehace la fila que cambia (`KeyedModel`) y no existe mientras no se ve. Fuera el tope de 30 audios, que ya no valía.

## PKG-04 · El instalador probado en un Windows limpio · 30-11-2026 · Claude
En Windows Sandbox el servicio MIDI no arranca y cada consulta espera unos 20 minutos: el programa se congelaba. Ahora se mira antes
el estado del servicio (`MidiGate.cpp`) y, si está parado, lo despierta otro proceso que muere con el programa. La comprobación va
en la consulta de JUCE, así que cubre también el dispositivo de audio guardado. La ventana inicial cabe en la pantalla. Plugins,
scripts y reinicio usan el .exe real. El script de stems incluye las pistas de instrumento.

## AFI-01 · El Afinador es un efecto más y la IA lo ajusta · 01-12-2026 · Claude
Pedido del usuario: no le gustaba el panel. Se quita la pestaña «Afinador» y su panel; AF-63 es una tarjeta de la cadena con su
pantalla, sus perillas y «IA: afinar». La mezcla automática afina sola («La IA decide») con la tonalidad del proyecto o, si no la hay,
con la que escucha y solo si está segura. No hay confirmación previa. La voz principal de la automatización es la que canta.

## INI-01 · COL-01 · Inicio solo navega y perfiles de colaboración · 01-12-2026 · Claude
**Inicio (pedido del usuario):** sin barra de control ni herramientas de edición; menús Archivo, Ver y Ayuda; botón Audio. Entrar en
Inicio pausa; Espacio, Shift+Espacio y F8 no hacen nada allí. **Colaboraciones:** al crear un lanzamiento se eligen artistas en «Con
(colaboración)»: se crea el perfil conjunto y el lanzamiento sale también en el de cada miembro, con la marca «con X».

## GEN-01 · PAR-01 · Género y compresión paralela medidos · 01-12-2026 · Claude
**Género:** el estilo «La IA decide» mide batería, graves, instrumentos y voz, elige entre 15 géneros (seis estilos de mezcla nuevos) y
dice cuánto confía; si no está seguro, lo avisa. Manda lo que se dijo al crear la base. **Paralela:** la dosis sale de cuánto varían las
sílabas tras el compresor y de lo que pide el género; antes era fija (6–10 %). El nivel de la voz no cambia.

## MAS-01 · Bus de mezcla y masters por plataforma · 01-12-2026 · Claude
**Bus de mezcla:** toda la canción se une en un bus con su fader, sus medidores y su rack (id 900000) antes del master; la mezcla
automática le pone la cola común. **Masters:** cada uno es un rack aparte (Spotify, Apple Music, YouTube, TIDAL, Amazon, Deezer, club,
descarga y los de antes). Ninguno suena hasta elegirlo; con «Sin master» se oye solo la mezcla. Se exportan por separado o todos.
**Arreglo:** cierre inesperado al mezclar (la biblioteca gráfica recogía un objeto muerto mientras el hilo de mezcla importaba módulos).

## ABL-01 · NUB-01 · Ableton y Nube · 01-12-2026 · Claude
**Ableton:** Abrir (menú, arrastrar o doble clic) lee proyectos de Live (.als): pistas, notas, audios, secciones, envíos, automatización,
efectos con equivalente y plugins VST3 con su estado. «Exportar para Ableton…» escribe un .als con sus audios; las pistas con efectos sin
equivalente van grabadas y, al lado y en silencio, la versión editable. Un informe dice qué entró igual, parecido o no entró.
**Nube:** Archivo › Nube… y el botón de Inicio. Cada subida es una versión completa (.afoz) en OneDrive, Drive, Dropbox o la carpeta que se
elija; no se pisa ninguna y avisa si otra persona subió antes. Abrir deja una copia en este equipo. También sube el formato de Ableton.
**Autoprueba:** «quitar Instrumentos y Batería» ya no depende del ruido de la habitación que entra por el micrófono.

## ASP-01 · Aspecto · 01-12-2026 · Claude
**Temas:** un tema es luz (Oscuro, Grafito, Claro) + color + fondo; letra, forma y medidas no cambian. Con una imagen los colores salen de ella;
con una escena (Montañas, Ciudad, Ondas, dibujadas con el color del tema) o sin fondo, se elige uno y su pareja es el complementario. Se guardan
con nombre y se comparten copiando su carpeta.
**Efectos y perillas:** pantalla a la izquierda y perillas en grupos con título, en el orden de la señal, iguales en todos los efectos. Las
perillas nacen en el cero cuando suben y bajan; Mayús = fino, doble clic = fábrica, doble clic en el número = escribirlo.
**Visuales:** las gráficas cambian de color con el tema; los botones elegidos se ven elegidos; retiradas las sombras duras que no se veían.
**Curso:** `docs/GUIA_DISENO_INTERFAZ.md` §12 (color, agrupación, perillas y cómo revisar una pantalla).

## WEB-01 · Página web · 01-12-2026 · Claude
Página en español e inglés (`web/`, se genera con `python web/build.py`) con capturas reales del programa; el selector de color cambia la captura
y la página. Metadatos para buscadores y redes, mapa del sitio y una acción de GitHub que solo publica a mano. Plan de lanzamiento, textos y sitios
en `docs/LANZAMIENTO.md`.

## FIX-MENU · 01-12-2026 · Claude · Menús desplegables sin texto
Síntoma (captura del usuario, programa instalado 0.4.0): al abrir cualquier menú desplegable (aspecto, modo de automatización, etc.) las filas salían vacías.
Causa: en `controls/Select.qml` cada fila mide 22 px y el estilo Basic le pone 12 px de relleno arriba y abajo: el texto quedaba con altura 0.
Arreglo: relleno vertical 0 y la fila se nombra a sí misma (`id: row`). Lo usan todos los menús desplegables, así que se arreglan todos a la vez.
Prueba nueva: tests/test_menus.py (falla sin el arreglo, pasa con él). El archivo corregido se copió al programa instalado en E:/AFO/EXE (el anterior se guardó en logs/Select_instalado_0.4.0.qml).

## FIX-HUB-DATOS · 01-12-2026 · Claude · Abrir desde el Hub no muestra una biblioteca vacía
Síntoma: «se desapareció mi proyecto». El usuario abrió AllForOne desde AF Hub: el Hub instaló su propia copia (AppData/Local/AFHub/Apps) y la lanzó con datos propios (AFHub/UserData/AllForOne, vacíos) y modelos vacíos, porque solo buscaba la instalación existente dentro de su carpeta. Las canciones estaban intactas en E:/AFO/EXE/datos.
Arreglo: el Hub busca la instalación de AllForOne también por el registro de Windows (InstallLocation del AppId del instalador) y usa sus `datos` igual que ya usaba sus `modelos`. Solo sin instalación previa usa los suyos.
En este PC falta esa entrada del registro (el programa sí está), así que el arreglo necesita reinstalar 0.4.1 para notarse. La copia de recuperación del Hub (proyecto sin guardar de 21:01) se copió a E:/AFO/EXE/datos/recuperacion.

## PKG-06 · 01-12-2026 · Claude · AllForOne 0.4.1 y AF Hub 0.5.1
Versión de arreglos: FIX-MENU (menús desplegables con texto) y FIX-HUB-DATOS (el Hub abre AllForOne con las canciones y modelos de la instalación existente).
Al empaquetar, la verificación del instalador del Hub encontró otro fallo: `afhub/launcher.cpp` tenía escrita la carpeta `AFHub-0.5.0`, así que con otra versión el Hub instalado no arrancaba (aviso oculto). Corregido y cubierto por `test_la_version_del_hub_es_la_misma_en_todas_partes`.
`afhub/verify_library.py` queda aislado del registro de Windows: en este equipo encontraba el AllForOne real y fallaba la comprobación de «nada instalado».
El instalador del Hub ya no lleva el paquete viejo allforone-0.4.0 (apartado en .cache/v12_paquetes_viejos).
Corrección de FIX-HUB-DATOS: la entrada de Windows de AllForOne nunca faltó; las herramientas de la sesión ven un registro aislado. Desde una terminal normal está (AllForOne 0.4.1 en E:\AFO\EXE\).

## REV-01 · REV-02 · REV-05 · 02-12-2026 · Claude
Desplazarse (REV-01): una rueda común (controls/PanWheel.qml) y una barra común (controls/ViewBar.qml) en Arreglo, Mezclador, cadena de efectos,
inserts y envíos, Inicio, laboratorio, notas, menús laterales, paleta de comandos y nueva pista. Rueda = arriba/abajo; Mayús+rueda y panel táctil =
a los lados (antes se ignoraba el deslizar lateral); Ctrl+rueda = zoom en el Arreglo, sin mover el centro; el Mezclador se recorre con la rueda sola
(antes solo con Alt); arrastrar el fondo ya no mueve la vista al revés de la mano.
Titileo (REV-02): la cadena de efectos rehacía todas sus tarjetas con cada valor que cambiaba (al reproducir, la automatización 12 veces por segundo);
ahora cada tarjeta vive mientras exista (KeyedModel). Al cambiar de pista se elige el primer efecto, no el último (antes la vista saltaba 80 ms
después). La cifra de CPU de la barra de estado se lee dos veces por segundo con ancho fijo (antes movía lo de su derecha en cada cuadro) y los
cortes durante la carga de un proyecto ya no se marcan en rojo.
Ícono (REV-05): nuevo, dibujado en vector por tools/hacer_icono.py (barras de colores que forman una onda); reemplaza icon.ico, assets/icon/*.png y
web/img/icon_32/256.png.
Nueva herramienta: tools/revisar_interfaz.py (--solo nav|fx|vistas) recorre el programa real con eventos de ratón y rueda y deja capturas.

## REV-03 · 02-12-2026 · Claude · Plantillas de proyecto
Pedido del 9-11 que no se había hecho. app/allforone/plantillas.py guarda la forma de la sesión en templates/<nombre>/ (plantilla.json y
.afo, con los archivos de instrumentos y efectos al lado); bridge: templateList, templateSave, templateLoad; Project.qml: newFromTemplate y
saveTemplate; ventana modules/TemplateBox.qml; entradas en Archivo («Nuevo desde plantilla…», «Guardar como plantilla…») y botón
«Plantillas» en Inicio. Una canción nueva de la biblioteca, aún vacía, recibe la plantilla y se guarda en su carpeta.

## REV-04 · 02-12-2026 · Claude · Revisión de la interfaz pensada para una persona (primer grupo)
Herramienta nueva tools/recorrido_interfaz.py: abre el programa real, recorre Inicio, Arreglo, cada página de Inspector y Navegador,
cada modo del Editor por tipo de pista, Mezclador y 10 ventanas, y en cada captura mide lo que ve una persona (contraste sobre el
color real del fondo, texto < 11 px, texto cortado o encimado, objetivos < 24 px sin espacio, botones de icono sin ayuda), solo
de lo que está arriba de verdad. Deja captura, captura con marcas numeradas y recorrido.json.
Arreglos: textos de 10 px a 11 px (Preset…, A/B, IA, PRE, AUTO, rol, Navegador); brillo de los visores marcado como adorno;
ElideTip (controls/ElideTip.qml): un texto que termina en «…» se lee entero al pasar el ratón (cabeceras de pista, carriles,
tiras, masters, instrumentos); inserts de la tira sin tapar las marcas IA; barra de estado: «sin guardar todavía» para un
proyecto nunca guardado y sin avisar de cortes con el transporte parado; Inicio con acción principal (acento en el «+ Nuevo»
que toca llenar o en «Volver al proyecto» si hay algo que retomar) y una lista vacía que dice cómo empezar.

REV-04h/i: Efectos relee la cadena cuando un id ya no existe (el aviso «efecto inexistente» tras abrir otro proyecto); la marca IA
usa inkOnAccent (en Claro era negro sobre azul) y los subtítulos del Navegador inkDim sin opacidad (Grafito). El recorrido cambia de tema
con setTheme y quita el aviso pasajero antes de cada medida.

## REV-04 · 02-12-2026 · Claude · Mezclador a 720 px y recorrido con teclado
REV-04g: con la ventana baja (cuerpo < 700 px) el Editor se pliega solo al entrar en el Mezclador y vuelve como estaba al salir;
si la persona lo abre ahí (Ctrl+E, doble clic en un insert) se respeta. El diseño guardado conserva el estado elegido, no el automático.
REV-04j: el foco con Tab desplaza cada lista que lo contiene lo justo para enseñarlo (Main.qml revealItem); el medidor del
Inspector toma el alto del fader y no el de su fila (la fila crecía a 271 px y dejaba S/M fuera de la caja, tampoco a ratón).
REV-04k: Ctrl+Tab / Ctrl+Shift+Tab (Ver › Ir a la zona siguiente/anterior) saltan entre menús, barra, Inspector, vista,
Navegador, Editor y estado. El recorrido (tools/recorrido_interfaz.py --solo teclado) pulsa Tab como una persona y mide en cada
parada si se ve, si tiene marca de foco y nombre, y que Ctrl+Tab recorra las zonas. Las teclas del piano roll se marcan como
recorte de desplazamiento (scrollClip): una fila a medias en el borde es normal.

## REV-04m · 02-12-2026 · Claude · pasada a 1920×1080
Archivos: el nombre de cada audio se lee entero al pasar el ratón (ElideTip); la etiqueta de tipo de la tira del Mezclador
muestra el tipo completo al pasar; el rótulo «VU» sube por encima del eje de la aguja. tools/recorrido_interfaz.py mide con el
tamaño que la ventana tiene de verdad (Windows la recorta si no cabe con el marco) y el recorrido con teclado llega a 400 pasos.

## REV-04 instalado · 02-12-2026
- E:\AFO\EXE actualizado con la revisión general REV-04 (04a–04m): foco con Tab visible, Ctrl+Tab entre zonas, Mezclador a 720 px, nombres cortados con su texto completo al pasar el ratón, temas Claro y Grafito sin fallos de contraste.

## v0.4.1 publicada · 02-12-2026
- Versión 0.4.1 beta en GitHub con instalador, ZIP y AF Hub 0.5.1.

## REV-10 · 02-12-2026
- Grabar con un driver que no entrega audio (p. ej. ASIO4ALL con un mando como entrada) ya no deja solo «La toma quedó vacía»: dice de qué dispositivo no llegó audio y que se revise la entrada en Audio.
