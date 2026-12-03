# Decisiones

## ECO-D01 · 28-11-2026 · Codex
No reorganizar el checkout ni cambiar el motor/puente de AFO. Hay cambios previos extensos en main y tareas H activas. Se amplía por paquetes hermanos en app/.

## ECO-D02
Documentación de ecosistema en Documentation/ según el acuerdo; documentación técnica histórica sigue en docs/. docs/TAREAS.md continúa siendo el único tablero, sin sobreescribir sus líneas.

## ECO-D03
QML nativo para ambas ventanas nuevas. Toda síntesis usa el motor C++ real existente en el hilo Qt; teoría y persistencia sí pertenecen a Python.

## ECO-D04
Primera instalación offline declarativa, sin ejecutar scripts ni tocar EXE/datos de AFO. Integridad y activación atómica no equivalen a autenticidad ni distribución terminada. Mantener versiones anteriores antes de implementar limpieza/desinstalación.

## ECO-D05 · Corrección de alcance visual
El usuario rechazó el menú de preguntas como experiencia de academia. Training M se reorganiza en rutas e interpretación con respuesta verificable. Referente funcional: https://support.yousician.com/hc/en-us/articles/204738372-Get-started-with-Yousician-piano . No se copia su catálogo ni se presenta un número ficticio de cursos completados.

## ECO-D06 · Ejecución autónoma
Los launchers nativos llaman al runtime compilado incluido, no a Python instalado ni a scripts BAT. Training M y AF Hub comparten Programs/AFRuntime-0.2; AFO sigue usando su distribución conservada EXE/. La actualización del runtime se versiona para conservar la anterior. Instalador perusuario sin borrar data/ al desinstalar. El mapa completo de proyectos MIDI/FX entre apps continúa pendiente; la entrega actual intercambia un WAV renderizado dentro de un .afo válido.

## VOZ-D01 · 29-11-2026
Nombre Cantoria para fusionar Training M + Vocalis. Qt6 Widgets/Python para interfaz y coordinación, C++20/JUCE independiente para audio/DSP, SQLite local. Reutilizar dependencias fijadas, no alterar motor Tracktion/AFO ni los cambios H existentes. Guardar código/datos anteriores como respaldo. El Hub nuevo es un launcher de dos aplicaciones; gestión avanzada de paquetes histórica no se presenta como implementada en este panel.

## UX-01 · Cantoria 0.2.0 · 29-11-2026
Se organiza y muestra una propuesta visual antes de implementar. Nueva experiencia nativa: Inicio, Aprender, Canciones, Mi voz y Progreso; práctica Escuchar→Cantar→Revisar; personalización y configuración avanzada apartadas del flujo inicial. Notas con nombres, curva real, mensajes comprensibles y recuperación sin señal sin puntuación. Se conservan los 24 módulos, grabación, MIDI, análisis del archivo real y datos. 30 pruebas pasan; recorrido y capturas normal/mínimo, contraste mínimo 6.80:1. Relevo: cantoria/docs/UX_HANDOFF.md; diseño previo: cantoria/docs/DISENO_EXPERIENCIA.md. El micrófono físico y los cursos completos continúan pendientes de validación/desarrollo.

## EX-01 · Cantoria 0.3.0 · Ejercicios y Libre
Ejercicios incorpora 15 escalas/modos y 9 patrones predeterminados, editor de notas/silencios/duraciones con deshacer, vista previa, guardado/carga SQLite y exportación MIDI. Tercera opción Libre para canción propia: guías de escala y posición de voz en directo, sin melodía obligatoria ni puntuación; toma local al detener. Presentación revisada normal/mínimo con desplazamiento cuando hace falta. 194 pruebas pasan; comprobación ASIO real recibe silencio sin inventar curva ni puntos. Detalles y relevo: cantoria/docs/EXERCISES_HANDOFF.md. Versiones anteriores y DAW conservados.

## HUB-01 · AF Hub 0.4.0 · 29-11-2026
Launcher independiente renovado, dos tarjetas con estados reales Instalar/Abrir, detección de programas existentes y vínculo manual. Instalación offline de Cantoria/AFO con paquetes incluidos, hashes, aislamiento y activación de versiones. Instalador con identidad AF propia, asistente español y accesos directos. 15 pruebas unitarias y pruebas reales de instalación/verificación de ambos programas; Cantoria empaquetado abre, AFO abre su GUI real con perfil de prueba. Instalación/apertura/desinstalación de AF Hub verificadas, datos y DAW original conservados. Paquete completo ~473 MB; sin servidor ni actualización remota ficticia. Empaquetado futuro de Cantoria deja de reemplazar AFHub.exe. Relevo: afhub/docs/HANDOFF.md.

## 30-11-2026 · Después del 1.0
Quedan para después, dicho claro: cambios de tempo a mitad de canción (clips, rejillas e IA suponen un tempo), compases con
denominador 8 (Tracktion cambia la duración del tiempo con el denominador) e interfaz en inglés (miles de textos).
La firma digital depende de comprar un certificado.

## 30-11-2026 · PKG-04 · El MIDI nunca espera
Ninguna consulta de winmm se hace en el programa con el servicio `midisrv` parado: colgada en un hilo cualquiera bloquea DirectSound.
Se parchea JUCE en `cmake/deps.cmake` con un puntero (`juce::afoMidiGate`) y no Tracktion: es el único punto común, y Cantoria, que
compila el mismo JUCE, lo deja nulo.

## 01-12-2026 · AFI-01 · La IA afina sin confirmar, pero solo si sabe la tonalidad
Orden: tonalidad de la cabecera; si no hay, análisis de los instrumentos con confianza ≥ 0,60; si no, no afina y lo dice. Una
confirmación de otro proyecto no vale. Un Afinador puesto por la persona manda sobre el de la mezcla.

## 01-12-2026 · COL-01 · Una colaboración es un perfil con miembros
El perfil conjunto es una carpeta de artista con `miembros`; el lanzamiento vive una sola vez, en ella, y los perfiles individuales lo
enseñan como compartido (no se copia y no se quita desde allí).

## 01-12-2026 · IA · El modelo propio, primero en el PC del usuario
Ver `MEZCLA_IA.md`: se aprenden valores de efectos, no audio; nada sale del PC sin consentimiento aparte.

## 01-12-2026 · GEN-01 · Género por medidas propias
Sin modelo externo: los de género disponibles no permiten uso comercial. Con menos de 0,55 de confianza se avisa.

## 01-12-2026 · MAS-01 · El bus va primero y los masters no se suman
El bus es una cadena más del motor (id 900000) delante de la del master. Cambiar de master sustituye el rack entero: nunca suenan dos.
Los módulos que usa el hilo de mezcla se importan antes en el hilo principal; los niveles por plataforma salen de `MEZCLA_IA.md`.

## 01-12-2026 · ABL-01 · Grabado y editable
El .als original nunca se modifica: entra como proyecto nuevo. Al exportar, lo que Live no puede sonar igual se graba y la pista editable queda al
lado en silencio. Los formatos salen de documentación pública; ningún código de terceros.
## 01-12-2026 · NUB-01 · Sin servidor ni cuentas
La nube es la que ya usa cada persona: el programa escribe paquetes en su carpeta sincronizada y el enlace se comparte con su servicio. Un paquete
solo puede llevar el proyecto y audios, se comprueba cada archivo (SHA-256) y nada se ejecuta. Un servidor propio queda como decisión futura.

## 01-12-2026 · ASP-01 · El tema no cambia formas
Rojo, amarillo y verde conservan su significado en todos los temas. El fondo solo se ve donde no hay texto; donde lo hay, se limita hasta 4,5:1.
Una imagen gris deja los colores de fábrica. Las escenas se dibujan en el equipo: no se descarga ninguna imagen.

## 01-12-2026 · WEB-01 · Sin seguimiento
La página no mide visitas ni carga nada de otros sitios. Dice sus límites (beta, sin firmar, interfaz en español, Ableton sin comprobar en Live).
El enlace de descarga apunta a las *releases* de GitHub, que hoy están vacías: se publica después de la *release*.

## 02-12-2026 · REV-06 · Tres lenguajes, cada uno en lo suyo
Se queda la división actual, sin unificar: unir todo en un solo lenguaje obligaría a rehacer 17 600 líneas de Python, 15 900 de QML y 6 200 de C++,
y cualquier lenguaje único sería peor en algo (Python no sirve para el audio en tiempo real; C++ hace lenta la interfaz y la IA).
- C++ (native/src): el sonido. Todo lo que suena o procesa audio en tiempo real; nunca Python en el callback de audio.
- Python (app/allforone): la lógica del proyecto, archivos, IA local y el puente con la interfaz (bridge.py).
- QML (app/allforone/qml): solo la interfaz. Colores solo desde theme/; las piezas comunes van en controls/ (PanWheel, ViewBar, KeyedModel).
Regla de orden: si algo se repite en dos vistas, va a controls/; si algo suena, va a C++; si guarda o calcula, va a Python.

## 02-12-2026 · REV-01 · Desplazarse como en cualquier programa de escritorio
Rueda = arriba/abajo; Mayús+rueda y panel táctil = a los lados; Ctrl+rueda = zoom. Arrastrar el fondo ya no mueve la vista (se sentía al revés):
solo las barras y la rueda. Donde la vista solo crece a lo ancho (Mezclador, cadena de efectos) la rueda sola la recorre. Una sola pieza (PanWheel)
para todas las vistas, para que se comporten igual.
## 02-12-2026 · REV-05 · Ícono propio en vector
Barras de colores (las pistas) que forman una onda: «todos en uno». Se dibuja con tools/hacer_icono.py; ningún arte ajeno ni recoloreo.

## 02-12-2026 · REV-03 · Una plantilla es la forma, no la canción
Lleva pistas, sonidos, efectos, mezcla y masters; no lleva audio grabado ni automatización (son de una canción). Notas y ritmos, solo si
se pide. Vive en templates/ junto a los temas, con su propio plantilla.json; no pisa otra del mismo nombre.

## REV-10 · 02-12-2026
Con ASIO4ALL mal configurado (un mando como entrada) no hay audio que grabar y AFO no puede cambiar el driver por su cuenta: se avisa con el nombre del dispositivo y se manda a Audio, en vez de un «toma vacía» sin explicación.
