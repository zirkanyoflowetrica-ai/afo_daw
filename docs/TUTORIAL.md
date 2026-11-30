# Horizonte: aprender con una canción real

Los archivos están en `E:\AFO\data\tutorial\Horizonte`.
La letra es original. ACE-Step local generó música y voz en español desde cero; Demucs separó batería, bajo, otros, voz y piano. No son grabaciones humanas ni instrumentos grabados por separado. La batería extraída tiene poca energía; la separación puede contener filtraciones.

## Recorrido

1. Abre `01_Horizonte_inicio.afo`. Pulsa Espacio, selecciona Voz y prueba Solo/Mute. Arreglo (F5) y Mezclador (F6) representan las mismas cinco pistas.
2. Selecciona una pista y mira su Inspector: volumen, panorama, rol vocal, envíos e inserts. Para una toma con tu micrófono, arma REC, elige entrada y usa Grabar en el transporte. Grabar otra toma conserva la anterior.
3. Con UMC22, elige escucha directa o procesada según [HOMOLOGACION.md](HOMOLOGACION.md). No actives ambas rutas para oír una única voz afinada.
4. Abre Explorar sonidos (F8). El contexto está a la izquierda, las variantes en el centro y el destino a la derecha. Una variante que reemplaza una pista queda como toma; no importes toda la canción otra vez.
5. Abre Mezcla automática, revisa que Voz tenga rol P (principal), y ejecuta Mezclar. Los faders e inserts de esa misma consola cambian. Compara A/B y ajusta manualmente. `02_Horizonte_mezcla.afo` es la etapa preparada.
6. Ejecuta Master automático. Revisa las mediciones reales y escucha el resultado. El objetivo de un preset no garantiza que se alcance: este ejemplo quedó por debajo de -14 LUFS. `03_Horizonte_master.afo` contiene esa etapa, no una certificación de sonoridad.
7. Guarda una copia y exporta WAV. `Horizonte_sin_mezcla.wav` y `Horizonte_master.wav` permiten comparar etapas. Iguala el volumen al valorar la calidad.

F1 abre la guía dentro del programa. Guarda los cambios de tu sesión antes de abrir una etapa del ejemplo.

## Reproducir la comprobación

Desde la raíz, con el entorno del proyecto:

```
.venv\Scripts\python.exe tools/create_tutorial.py
.venv\Scripts\python.exe tools/verify_tutorial.py
```

El generador conserva sus resultados para poder continuar sin volver a generar. Petición, letra, eventos y archivos separados documentan su origen.
El verificador escribe `verificacion.json` y capturas. Si un paso falla, se detiene y lo registra; no se considera recorrido aprobado por existir los proyectos.
Los resultados y pendientes vigentes están en [ESTADO_ACTUAL.md](ESTADO_ACTUAL.md).
