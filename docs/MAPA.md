# Mapa del proyecto

Qué hay en cada carpeta, quién manda en cada tema y qué sobra. Si una carpeta no está aquí, es que falta apuntarla.

## Código (en git)

| Carpeta | Qué es |
|---|---|
| `native/` | Motor de audio C++ (Tracktion + JUCE), efectos e instrumentos propios y sus pruebas |
| `app/allforone/` | El DAW: puente Python y, en `qml/`, la interfaz |
| `app/allforone/mixer_v42/` | Mezcla automática original; no se toca |
| `app/afcore/`, `app/training_m/` | Núcleo común y ejercicios del ecosistema |
| `app/af_hub/` | Almacén de paquetes y orden de consola. Su ventana abre la de `afhub/` (su `Main.qml` ya no se usa) |
| `afhub/` | AF Hub vigente: biblioteca, instalación, actualización |
| `cantoria/` | Cantoria (academia de voz) |
| `templates/` | Temas |
| `ejemplos/` | Proyecto del tutorial y la instrumental del productor (DEMO IA) |
| `scripts/` | Guiones para el usuario (menú Scripts) |
| `tests/`, `tools/`, `cmake/`, `installer/` | Pruebas, construcción y empaquetado |

## Documentos: dónde se apunta cada cosa

| Tema | Archivo |
|---|---|
| Tareas (único tablero) | `docs/TAREAS.md` |
| Cómo se usa | `README.md`, `docs/TUTORIAL.md` |
| Interfaz | `docs/GUIA_DISENO_INTERFAZ.md` |
| IA local | `docs/IA_LOCAL.md` |
| DAW por dentro | `docs/INTERFAZ_NATIVA.md`, `docs/BIBLIOTECA_NATIVA.md`, `docs/FLUJO_PROFESIONAL.md` |
| Ecosistema (Hub, Cantoria, Training M) | `Documentation/` |
| AF Hub | `afhub/README.md`, `afhub/docs/HANDOFF.md` |

## Se generan solos (fuera de git)

`.venv/ .toolchains/ .deps/ .cache/ build/ data/ logs/ EXE/ release/ Programs/ HubPackages/ HubCatalog/`
y los `.exe` de la raíz. **`EXE/datos` y `EXE/modelos` son del usuario**: no se borran nunca.

## Candidatos a limpiar (no se borra nada sin permiso)

| Qué | Por qué | Antes hay que |
|---|---|---|
| `Programs/Cantoria-0.1.0…0.2.0`, `release/Cantoria-0.1*…0.2*` | versiones viejas | confirmar que el Hub ya no las enlaza |
| `release/TrainingM-AFHub-*` | instaladores del lanzador histórico | decidir qué lanzador queda |
| `app/af_hub/qml` | ventana vieja; `AFHub.bat` y `af_hub.gui` abren ya la de `afhub/` | que Codex cierre ECO-02 |
| `HubPackages/allforone-0.3.0.zip` | del 27-11, sin H1 ni H2 | reempaquetar |

## Aviso sobre los nombres de tarea

En `E:\AFO` hay líneas H1–H7 de Codex sin confirmar que **no son** las H1 y H2 de Claude ya publicadas. Al unirlas se
renombran como XH1–XH7. Desde ahora cada lote nuevo lleva prefijo propio (`ORG-`, `HUB-`, `PRO-`…).
