# Relevo Claude ⇄ Codex
Fecha: 28-11-2026. Agente saliente: Codex. Tarea ECO-01 en docs/TAREAS.md; implementación confirmada en c9b3691.

Leer AGENTS.md, este archivo y el tablero. No asumir que el producto está acabado. No tocar ni confirmar cambios previos de H1-H6. main ya estaba sucio; ver logs/ecosystem/git-before.txt y existing-changes.patch.

Implementado: teoría/progreso AFCore; 21 ejercicios Training M con 12 notas reproducidas por el motor nativo; panel AF Hub y CLI de instalación local versionada con hashes y reparación; documentación en español.

Siguiente lote: cerrar autoprueba de AFO sin mezclar reparaciones con ECO-01; añadir selección aleatoria y paleta editable al nota-color; extraer adaptador de audio hacia AFCore con pruebas de afinación/tiempo; completar Hub con manifiestos autenticados, dependencias, recuperación y espacio disponible antes de admitir paquetes remotos. Reclamar archivos en el tablero antes de editar.

Bloqueos heredados: grabación/stems/congelación en autoprueba anterior, UMC22 sin medición física, master del tutorial y sonoridad; no se consideran reparados. Leer docs/ESTADO_ACTUAL.md para detalle. No se ha contactado ni ejecutado Claude.

Revisar TESTING.md para resultados actuales. ECO-01 cerrado como lote inicial con commit c9b3691 y verificaciones registradas. Las fases posteriores permanecen pendientes. No incluir cambios ajenos al preparar commit.

Resultado nuevo: autoprueba AFO ejecutada, código 1; fallo de distribución del mezclador (tiras cortadas), no se tocó su QML. Ventanas nuevas cargadas y revisadas en captura. Priorizar diagnóstico del tamaño/scroll del mezclador en una tarea propia H antes de homologación final.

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
