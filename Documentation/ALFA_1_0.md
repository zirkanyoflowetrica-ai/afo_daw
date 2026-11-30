# Qué falta para el alpha 1.0 oficial

Análisis del 29-11-2026 sobre el código, las pruebas y los paquetes reales (versión 0.4.0, Hub 0.5.0), no sobre la
documentación. «Alpha 1.0» aquí quiere decir: **otra persona, en otro PC, lo instala, hace una canción entera y no
pierde trabajo**. Puede faltarle amplitud; no puede faltarle confianza.

## Lo que ya está listo

| Área | Estado comprobado |
|---|---|
| Motor, mezcla, envíos, VCA, cadena lateral, congelar, automatización | Con pruebas de señal |
| Biblioteca nativa | 96 de 96 módulos |
| Grabación multipista, punch, tomas, MIDI de teclado, piano roll | Con pruebas de motor |
| IA local: producir, voces, separar, rehacer, mezclar y masterizar | Producción real en ventana medida |
| Proyecto, biblioteca artista › álbum › canción, visuales, stems | Con pruebas |
| Empaquetado EXE + instalador + Hub | EXE, ZIP, instalador y Hub hechos; autoprueba del EXE sin fallos; instalado en el PC de desarrollo con los datos intactos |

## Bloquea el alpha (sin esto no se publica)

| # | Qué falta | Cómo está hoy | Se da por hecho cuando | Tamaño |
|---|---|---|---|---|
| 1 | **Autoguardado y recuperación tras un cierre** | **Hecho (ALFA-02)**: copia cada 10 s y barra «Recuperar» en Inicio; probado matando el proceso | Matar el proceso a mitad de una canción y recuperarla al abrir, con sus efectos y notas | M |
| 2 | **Deshacer global** | **Hecho (ALFA-04)**: historial único, 37 operaciones de ida y vuelta | Un historial único; la autoprueba deshace y rehace una operación de cada tipo | G |
| 3 | **Escucha humana** | Todo lo sonoro está medido (dB, LUFS, Hz); nadie ha valorado los 77 efectos del navegador, los instrumentos ni las mezclas | Lista de escucha por módulo firmada por ti, con arreglos | M (tu tiempo) |
| 4 | **Prueba con hardware real** | **Herramienta hecha (ALFA-06)**: Audio › Medir latencia y Compensar; falta usarla con tu equipo | Grabar voz y teclado reales, latencia medida y compensada, sin cortes a 128–256 muestras | M (necesita tu equipo) |
| 5 | **Windows limpio** | **Hecho (PKG-04)**: instalar, abrir, autoprueba, reinstalar y desinstalar en Windows Sandbox; falta ver SmartScreen | Instalar, abrir, producir, actualizar y desinstalar en una máquina virtual sin Python ni Visual Studio, conservando datos | M |
| 6 | **Aguante** | **Hecho (ALFA-06)**: una hora con 64 pistas sin cortes; 50 aperturas de 5 s, memoria estable | 64 pistas con efectos durante 1 h sin cortes; abrir y guardar 50 veces sin crecer en memoria; medidor de CPU y cortes a la vista | M |
| 7 | **Proyecto que viaja** | **Hecho (ALFA-07)**: «Guardar copia con todo…» y búsqueda de lo que falta | «Guardar con todo»: copia medios al proyecto, abre en otro PC; buscar archivos perdidos | M |
| 8 | **Publicación legal** | AGPLv3 exige el código de cada binario; hay pesos de separación con términos sin aclarar | Etiqueta en GitHub por versión, avisos dentro del instalador, revisión de modelos y samples | P |
| 9 | **Repositorio unido** | Commits sin publicar aquí; en `E:\AFO` hay 77 archivos de Codex sin confirmar | Una sola rama `main` limpia con las dos líneas (XH1–XH7) y la suite en verde | M |

### Encontrado y arreglado durante este análisis

- **ALFA-01:** la velocidad y el tono de un clip se perdían al guardar. Reproducido con una prueba que fallaba y corregido.
- **PKG-02:** en un equipo sin modelos, «Pista nueva» enseñaba párrafos largos. Lo detectó la autoprueba del EXE.

Que apareciera ALFA-01 dice que falta una **prueba de ida y vuelta de todo el proyecto** (cada dato editable se guarda,
se abre y coincide). Va con el punto 1. Ya hay un caso visto en el código y sin probar: una pista de audio a la que se
le borran todos los clips podría volver con el audio entero, porque al abrir solo se aplican las listas no vacías.

## Muy recomendable en el 1.0

| # | Qué | Hoy |
|---|---|---|
| 10 | Exportar FLAC y MP3, 16/24/32 bits y elegir tramo | **Hecho (ALFA-10)** |
| 11 | Compases distintos de 4/4 y cambios de tempo | **Hecho (ALFA-11)**: compases 2/4 a 7/4. Cambios de tempo: después del 1.0 |
| 12 | Elegir salida por pista (auriculares, monitores B) | **Hecho (ALFA-12)**; sin oír: hace falta una interfaz con más de 2 salidas |
| 13 | Aprender controles MIDI y atajos configurables | **Hecho (ALFA-13)** |
| 14 | Accesibilidad: lector de pantalla y foco con teclado | **Hecho (ALFA-14)** |
| 15 | Doble clic en un `.afo` abre el programa | **Hecho (ALFA-15)** |
| 16 | Avisar de versiones nuevas y enviar un informe de fallo (solo si el usuario quiere) | **Hecho (ALFA-16)** |
| 17 | Firma digital del EXE y los instaladores | Sin firma: Windows avisa (SmartScreen). El certificado cuesta dinero |
| 18 | Interfaz en inglés | Después del 1.0 |
| 19 | Escalas 125 %, 150 % y 200 %, y dos monitores | **Hecho (ALFA-19)**: 100, 125, 150 y 200 % |
| 20 | Pruebas continuas en GitHub | **Hecho (ALFA-20)**: corre al subir a GitHub, en verde |

## Puede esperar al 1.x

CLAP; AAF/OMF; vídeo y SMPTE; surround; superficies de control; notación; colaboración.

## Del ecosistema (no bloquea AllForOne)

Cantoria y Training M son iniciales; el Hub no desinstala ni limpia versiones viejas, y sus paquetes no van firmados.
Propuesta: publicar AllForOne alpha 1.0 sin esperar a las academias, que salen como «vista previa».

## Orden propuesto

1. **0.5** — 1 (autoguardado), 7 (proyecto que viaja) y 15: que nadie pierda trabajo.
2. **0.6** — 2 (deshacer global).
3. **0.7** — 6 (aguante y medidor de CPU), 10 (formatos) y 12 (salidas).
4. **0.8** — 11 (compases y tempo), 13 y 14.
5. **0.9** — 3 y 4 contigo (escucha y hardware), 5 (Windows limpio), 19.
6. **Alpha 1.0** — 8 y 9: ramas unidas, etiqueta, avisos, instaladores y notas de la versión.

Tamaños: P = una sesión corta · M = una o dos sesiones · G = varias.

## Lo que necesito de ti

Escuchar (3), conectar micrófono e interfaz (4), decidir el certificado (17) y decir qué se hace con las líneas de Codex (9).
