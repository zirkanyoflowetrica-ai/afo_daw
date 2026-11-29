# Decisiones

## ECO-D01 · 28-11-2026 · Codex
No reorganizar el checkout ni cambiar el motor/puente de AFO. Hay cambios previos extensos en main y tareas H activas. Se amplía por paquetes hermanos en app/.

## ECO-D02
Documentación de ecosistema en Documentation/ según el acuerdo; documentación técnica histórica sigue en docs/. docs/TAREAS.md continúa siendo el único tablero, sin sobreescribir sus líneas.

## ECO-D03
QML nativo para ambas ventanas nuevas. Toda síntesis usa el motor C++ real existente en el hilo Qt; teoría y persistencia sí pertenecen a Python.

## ECO-D04
Primera instalación offline declarativa, sin ejecutar scripts ni tocar EXE/datos de AFO. Integridad y activación atómica no equivalen a autenticidad ni distribución terminada. Mantener versiones anteriores antes de implementar limpieza/desinstalación.
