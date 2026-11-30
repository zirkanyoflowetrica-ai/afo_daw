# Registro de modificaciones

## ECO-01 · 28-11-2026 · Codex · Lote inicial cerrado en c9b3691
Objetivo: establecer coordinación y primera sección funcional sin alterar los cambios de AFO.
Archivos: app/afcore/*, app/training_m/*, app/af_hub/*, tests/test_ecosystem.py, TrainingM.bat, AFHub.bat, Documentation/*, CLAUDE.md; apéndices en AGENTS.md y docs/TAREAS.md.
Decisiones: ECO-D01 a ECO-D04. Se conserva el diff previo en logs/ecosystem/existing-changes.patch y estado en git-before.txt; los archivos no rastreados originales permanecen en su sitio (el patch no los incluye).
Resultados: consultar TESTING.md para comandos y evidencia. No se modifica ni se empaqueta el DAW. Pendientes: roadmap y handoff.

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
