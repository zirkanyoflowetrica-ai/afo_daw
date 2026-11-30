# Licencias y distribución
AFO declara GNU AGPL v3 en LICENSE. El código añadido forma parte del mismo repositorio y conserva ese marco. Inventario existente: THIRD_PARTY_NOTICES.md; motor JUCE/Tracktion, bindings pybind11, Qt/PySide6 y dependencias Python según archivos fijados del repositorio.
Antes de distribuir componentes separados, revisar obligaciones de cada dependencia, código fuente correspondiente, avisos y términos de modelos/samples. No se han descargado recursos nuevos ni copiado materiales de cursos comerciales. Preguntas iniciales redactadas para este proyecto. Firmas de paquetes y manifiesto de licencias por recurso pendientes.

## Revisión para publicar (ALFA-08, 30-11-2026)

| Qué | Resultado |
|---|---|
| AllForOne | AGPLv3; compatible con JUCE (AGPLv3), Tracktion (GPLv3), ASIO SDK (GPLv3), pedalboard y parselmouth (GPLv3) |
| Qt / PySide6 / FFmpeg / libsndfile / soxr | LGPL: van como DLL sueltas, sustituibles |
| Módulos de Qt solo GPL y Chromium | Iban en el paquete sin usarse (230 MB); se excluyen en `tools/package.ps1` y el empaquetado falla si vuelven |
| Textos dentro del paquete | `licencias/` con `LEEME.md`, hecho por `tools/licencias.py` a partir de lo instalado; falla si falta uno |
| Aviso en la interfaz | Ayuda › Licencias y código fuente |
| Modelos | Comprobado el 30-11-2026 en la ficha de cada uno: ACE-Step 1.5 MIT, MIDI-LLM Llama 3.2 Community, Demucs ggml MIT. No se distribuyen |
| Pesos de DrumSep | Términos sin aclarar: no están en el programa |
| Sonidos | De fábrica los calcula el motor; la canción de ejemplo se hizo con el programa |
| Código de cada binario | Etiqueta `vX.Y.Z` en GitHub con el mismo número que el paquete. **La pone el dueño del repositorio al publicar** |

Aclaración: es una revisión técnica, no asesoría legal.
