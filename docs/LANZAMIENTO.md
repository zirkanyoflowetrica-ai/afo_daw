# Lanzamiento de AllForOne (WEB-01)

Nada de esto se publica solo. Cada punto marcado **TÚ** usa tu cuenta o necesita tu visto bueno.

## Orden

El enlace de descarga tiene que funcionar el primer día, así que la página va después del instalador.

1. Escucha humana y la lista de `Documentation/ALFA_1_0.md` sin bloqueos, o anunciarlo como beta con sus límites a la vista.
2. **TÚ** · Subir los commits, poner la etiqueta `v0.4.0-beta` y crear la *release* con `AllForOne-0.4.0-Setup.exe` y su SHA-256.
   La AGPLv3 pide que cada binario tenga su código: la etiqueta lo cumple.
3. Antes de anunciar, aclarar las condiciones de los pesos de separación (punto 8 de `ALFA_1_0.md`).
4. **TÚ** · GitHub › Settings › Pages › Source: GitHub Actions. Después, Actions › «Página web» › Run workflow.
   La acción solo corre a mano: subir commits no publica la página.
5. **TÚ** · Google Search Console y Bing Webmaster Tools: añadir la dirección y enviar `sitemap.xml`.
6. Comprobar: [Rich Results Test](https://search.google.com/test/rich-results), vista previa del enlace en WhatsApp y Discord,
   PageSpeed en móvil.
7. Anunciar (abajo), espaciado en dos semanas y contestando lo que llegue.

## Que la encuentren

| Qué | Dónde está |
|---|---|
| Título, descripción, dirección canónica, español e inglés (`hreflang`) | `web/build.py · head` |
| Datos para buscadores: programa gratis, versión, sistema, preguntas | JSON-LD en las dos páginas |
| Vista previa al compartir (1200 × 630, una por idioma) | `web/img/og.png`, `og-en.png` |
| Mapa del sitio y robots | `sitemap.xml`, `robots.txt` |
| Rápida: sin peticiones a otros sitios, imágenes WebP, carga diferida | toda la página |
| Privacidad: sin cookies ni medición de visitas | no hace falta aviso de cookies |

**Nombre.** «AllForOne» a secas compite con muchas cosas. Escribe siempre «AllForOne DAW» en títulos, vídeos y etiquetas: es lo que se puede
llegar a ganar. Un dominio propio ayuda (comprarlo es decisión tuya); se cambia en `BASE`, en `web/build.py`.

**Búsquedas a las que responde la página:** DAW gratis para Windows, DAW con IA local, mezclar con IA sin suscripción, abrir proyecto de
Ableton sin Ableton, generar música con IA en mi PC; *free DAW with local AI, open source DAW Windows, ACE-Step DAW, AI mixing offline*.

**GitHub (TÚ, cuesta cinco minutos y es lo que más se indexa):**
- Descripción: «Free Windows DAW with local AI: record, compose, mix and master. VST3, ASIO, Ableton Live projects.»
- Sitio web: la dirección de la página.
- Temas: `daw` `audio` `music-production` `vst3` `asio` `juce` `tracktion` `qml` `local-ai` `music-generation` `mixing` `mastering` `ableton` `windows`.
- Imagen social: `web/img/og-en.png`.

## Dónde anunciar

Lee las normas de cada sitio el mismo día: cambian, y en varios la promoción propia solo vale en un hilo o un día concretos.

| Sitio | Por qué | Qué llevar |
|---|---|---|
| Hacker News (Show HN) | Código abierto + IA local | Texto inglés, contestar en directo |
| Reddit: r/opensource, r/LocalLLaMA, r/WeAreTheMusicMakers, r/edmproduction, r/trapproduction | Cada uno por un motivo distinto; no el mismo texto | Vídeo de 60 s |
| KVR Audio | Base de datos de programas de audio: deja una ficha permanente | Ficha y noticia |
| Hispasonic | La comunidad en español | Texto español en el foro |
| AlternativeTo | Busca quien quiere dejar un DAW de pago | Ficha |
| Foro y Discord de JUCE, Tracktion y ACE-Step | Lo hicieron posible y les interesa | Agradecimiento y cómo se usa |
| YouTube | Lo que más se busca de un DAW es «cómo se hace» | Un vídeo por tarea, 2–4 min |
| TikTok, Reels, Shorts | El color que cambia y «escribo y sale una pista» se entienden sin sonido | 15–30 s verticales |

## Vídeos (en este orden)

1. **«De una frase a una canción, sin internet»** (60 s): escribir el pedido, las pistas entrando, sonar.
2. **«Qué hizo la mezcla automática»** (2 min): antes y después, abrir una cadena, cambiarla.
3. **«Abro un proyecto de Ableton sin Ableton»** (90 s): solo cuando alguien lo haya comprobado con un Live real.
4. **«Elige una foto y el programa toma sus colores»** (20 s).

La música de los vídeos: tuya o hecha en el programa; nunca una canción sin publicar por descuido.

## Textos

**Corto, español**
> AllForOne es un DAW gratis y de código abierto para Windows. Grabas, compones, mezclas y masterizas, y la IA trabaja dentro de cada pista en tu
> propio equipo: sin cuenta, sin suscripción y sin subir tu música. Es una beta y busco gente que la rompa.

**Show HN**
> Show HN: AllForOne, an open-source Windows DAW with local AI (C++/JUCE/Tracktion, Qt Quick)
>
> I built a full DAW where generation, stem separation, mixing and mastering run on your own GPU (Vulkan) or CPU. AI results are ordinary tracks, notes,
> effects and automation you can edit. It opens and exports Ableton Live sets, hosts VST3 and records over ASIO. AGPLv3, no account.
> It is a beta: Spanish UI for now, unsigned installer, and the .als export has not been checked on a real copy of Live. Feedback on that is the most useful.

**Hispasonic / KVR**
> Versión 0.4 beta. 79 efectos y herramientas propias, 16 instrumentos, piano roll, tomas y punch, medidor LUFS, un master por plataforma, VST3 y ASIO.
> La mezcla automática reconoce el género y deja todo a la vista: faders, efectos y automatización que se cambian a mano. Agradezco oír qué suena mal.

## Cómo saber si funciona, sin espiar

Descargas de la *release* y estrellas (GitHub las cuenta), búsquedas e impresiones (Search Console), fallos e ideas abiertos. Objetivo honesto
del primer mes: 100 descargas y 10 personas que terminen una canción y cuenten qué les frenó.
