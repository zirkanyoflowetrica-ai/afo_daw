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
