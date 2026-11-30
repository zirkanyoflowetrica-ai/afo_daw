# AllForOne: qué está listo y qué falta

Actualizado: 27 de noviembre de 2026. Este documento es el resumen para el usuario.
El tablero de asignación sigue siendo [TAREAS.md](TAREAS.md): no se crea otro tablero independiente.
Una marca histórica «V» significa entregado en ese lote; no garantiza que todas las pruebas actuales pasen.

## Ejecución por procesos

| Proceso | Estado | Evidencia / siguiente paso |
|---|---|---|
| P1 · Auditoría de MD de Claude | Revisado | C1–C36 y lotes G figuran entregados; `COMPETIR_CON_PRO_TOOLS.md` contenía pendientes ya implementados. Se marcó su carácter histórico y el backlog aún no entregado |
| P2 · Compilación del motor | En curso | Compilación incremental para devolver los errores reales de Tracktion al puente |
| P3 · Regresiones | En curso | La autoprueba actual confirma armado, pero falla la toma; pruebas independientes reproducen grabación y congelación. Registro `logs/proceso_motor_pruebas.log` |
| P4 · Tutorial y master | En diagnóstico | Comparar estado del motor antes/después de reabrir, además del audio |
| P5 · UMC22 | Preparación | El usuario confirmó que dispone de cable; pendiente indicar conexión y medir, sin asumir que está conectado |
| P6 · Ejecutable e instalador | Compilando | Nuitka en curso; `logs/empaquetar_homologacion.log`. EXE anterior conservado hasta pasar validación |

Las propuestas de evolución del documento comparativo (AAF/OMF, Atmos, vídeo, etc.) se conservan como backlog; no son pruebas ni tareas ya implementadas. Las tareas de reparación y homologación activas son H1–H6.

## Cambios de homologación presentes en el código

| Área | Resultado | Comprobación |
|---|---|---|
| Mezclador e Inspector | Comparten inserts y envíos reales; cambios visibles en ambas vistas | Prueba con canción completa y motor nativo |
| Archivos | Lista las pistas del proyecto; no mantiene otra sesión que se pueda vaciar por separado | Inspección QML |
| Tomas y variantes IA | Cambiar una fuente conserva la anterior como toma; la mezcla usa la toma vigente | Regresión de fuente/tomas |
| Dos pistas con el mismo WAV | Mantienen identidades independientes | Regresión de importación duplicada |
| Grabación | REC en cabecera de pista, entrada/monitor en Inspector y Grabar/Parar toma en transporte | Armado real de pista de audio, sin depender del panel Grabar |
| Master | A/B depende de los inserts reales; estadísticas y versiones persisten | Pruebas de sesión; recorrido completo en revisión |
| Identidad | Grafito azul, turquesa para selección, icono vectorial círculo-cable | Temas y capturas; revisar autoprueba final |
| Tutorial Horizonte | Canción original de 40 segundos con voz generada localmente, separada en cinco pistas, mezcla y master del motor | Archivos reales en `data/tutorial/Horizonte` |

## Pendientes abiertos (H1, H2, H3)

1. **Cerrar la autoprueba completa.** La ejecución de referencia ya fallaba en grabación vacía, exportación de stems y congelación. Ver `logs/homologacion_baseline.log` y comparar con la ejecución final; no tratarlos como aprobados.
2. **Medir grabación y escucha con la UMC22.** El armado integrado está probado; falta grabar una interpretación audible y medir la latencia real de ida y vuelta con ASIO4ALL. No se ha instalado ni cambiado su controlador.
3. **Afinación para cantar.** AF-60 declara unos 15 ms internos (`0.5 × ventana de 30 ms`), además de tarjeta y búfer. Optimizar un modo de baja latencia requiere trabajo DSP y pruebas de calidad; no está resuelto cambiando un botón.
4. **Reapertura del tutorial.** La primera comparación después de masterizar mostró dos muestras de diferencia; alineada, correlación 0,99898. Un diagnóstico independiente con dos renders y reapertura del proyecto guardado dio resultados idénticos. Falta cerrar la causa de la transición desde la masterización.
5. **Objetivo de sonoridad.** El preset de plataformas no alcanzó -14 LUFS en este ejemplo: informó aproximadamente -21,47 LUFS, conservando dinámica. Es un resultado real, no un master certificado para ese objetivo.
6. **Mezcla automática de instrumentos nativos.** Revisar el análisis de pistas de sintetizador/MIDI: el flujo de fuentes actual analiza archivos de audio vinculados. No afirmar que analiza todos los instrumentos por estar visibles en la consola.
7. **Completar recorrido visual y empaquetado.** Las modificaciones se prueban desde el código fuente. El ejecutable instalado no se considera actualizado hasta generar y validar el paquete.

## Qué documento leer

| Documento | Para qué sirve |
|---|---|
| [TAREAS.md](TAREAS.md) | Dueño, estado y criterio de cierre de cada tarea |
| [HOMOLOGACION.md](HOMOLOGACION.md) | Decisiones de interfaz, integración, UMC22 y fuentes consultadas |
| [TUTORIAL.md](TUTORIAL.md) | Recorrido del proyecto Horizonte |
| [DISENO_DAW.md](DISENO_DAW.md) | Distribución de la ventana profesional |
| [GUIA_DISENO_INTERFAZ.md](GUIA_DISENO_INTERFAZ.md) | Lista de comprobación de interfaz |
| [MASTER_PROMPT.md](MASTER_PROMPT.md) | Especificación general del proyecto |
| [IA_LOCAL.md](IA_LOCAL.md) | Motores, modelos y generación local |
| [FLUJO_PROFESIONAL.md](FLUJO_PROFESIONAL.md) | Diseño e historial de los lotes F y G; no es un tablero de pendientes |

Los documentos de diseño son especificaciones. Su contenido no sustituye los resultados de prueba.

Última regresión dirigida: **20 pruebas aprobadas** (`test_homologacion`, `mixer_v42`, `test_live_mix`, `test_live_automation`), registro `logs/homologacion_pytest_final.log`. Captura del flujo integrado: `data/tutorial/Horizonte/06_grabacion_integrada.png`; sin errores QML en esa apertura. Esto no equivale a haber aprobado la autoprueba completa ni a haber medido la latencia física.
