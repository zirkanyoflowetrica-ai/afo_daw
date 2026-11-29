# Arquitectura y reutilización

| Área | Propietario actual | Integración incremental |
|---|---|---|
| Audio, síntesis, DSP, captura | native/src + JUCE/Tracktion | Reutilizar motor a través de EngineHost, hilo principal Qt |
| Mezcla automática | app/allforone/mixer_v42 | Conservar literalmente; no extraer sin regresión musical |
| Sesión .afo y MIDI | app/allforone/project.py, engine_host.py | Diseñar intercambio versionado antes de escribir proyectos desde Training M |
| Teoría y progreso | app/afcore | Independiente de UI y DSP; versión 0.1.0 |
| Educación | app/training_m | Contenido + evaluación + QML; audio por el motor C++ existente |
| Aplicaciones y paquetes | app/af_hub | Panel QML, CLI, almacenamiento en data/af_hub |

AFO queda en su sitio. No se crean copias de motores ni modelos. La primera integración es de Training M hacia el motor de AFO; el DAW todavía no depende de AFCore. Las apps nuevas requieren el checkout y su entorno; la distribución independiente es una fase posterior.

Progreso: data/training_m/progress.sqlite3, configurable mediante AF_DATA_DIR. Audio reutiliza las rutas de AFO (AFO_DATA_DIR para aislar pruebas). El callback de audio nunca pasa por Python.

Paquetes: package.json con schema=1, id, version y files {ruta relativa: SHA-256}. Copia a staging, valida cada hash, renombra a revisión nueva y activa installed.json con os.replace. Versiones anteriores quedan intactas. No se ejecuta contenido durante la instalación. Un fallo antes de activar deja la revisión anterior; un corte puede dejar staging/revisiones huérfanas. Un lock residual debe investigarse antes de retirarlo manualmente. No hay limpieza automática ni rollback de interfaz todavía.

El manifiesto local debe ser confiable: SHA-256 no autentica al editor. Se rechazan traversal, enlaces detectables, nombres reservados y colisiones por mayúsculas. No es un aislamiento frente a un atacante local que modifique carpetas simultáneamente. Firmas, límites de disco, dependencias, caché por contenido y recuperación tras apagón pendientes antes de distribución.
