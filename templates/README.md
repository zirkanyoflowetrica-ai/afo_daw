# Temas de AllForOne

Un tema es **luz + color + fondo**. La letra, la forma y las medidas son siempre las mismas.

- **Hacer uno:** botón **Aspecto** de la cabecera → elige luz, fondo y color → escribe un nombre → **Guardar tema**.
- **Compartirlo:** copia su carpeta en la carpeta `templates` de otro AllForOne (junto a `AllForOne.exe`). Lleva sus imágenes
  dentro. Comparte solo imágenes tuyas o con permiso. Al actualizar el programa se conservan los temas que hayas añadido.

```json
{
  "name": "Mi tema",
  "light": "Oscuro",
  "look": { "hue": 30, "auto": false },
  "backdrop": { "mode": "image", "layers": ["1.png"], "hues": [30, 200], "dark": "#000000", "light": "#ffffff",
                "intensity": 50, "atten": 40, "zoneAlpha": 20 }
}
```

- `light`: Oscuro, Grafito o Claro.
- `look.hue`: matiz OKLCH (0–360) del que sale todo; su pareja es el complementario o el más lejano de la imagen.
  −1 = los colores de fábrica. `auto` = el que más pesa en la imagen.
- `backdrop.mode`: `none`, `image` o `parallax` (capas de atrás a delante, en esta misma carpeta).
- También se puede escribir `colors`, `tracks` y `modules` a mano (claves en `app/allforone/qml/theme/Theme.qml`, objeto
  `base`). Un `style` o una `font` de un tema antiguo ya no hacen nada.

Las carpetas con `"legacy": true` son los temas retirados el 26-11-2026. `AllForOne` guarda además la plantilla original.

# Plantillas de proyecto

Una plantilla es la **forma** de un proyecto para empezar otros igual: pistas, instrumentos con su sonido, efectos con sus valores,
envíos, grupos VCA, volumen y paneo, bus y masters, tempo, compás y tonalidad. No lleva lo grabado (las pistas de audio quedan
vacías, listas para grabar) ni la automatización. Con «Con notas» también lleva notas, ritmos, acordes y secciones.

- **Hacer una:** Archivo › Guardar como plantilla…, o **Plantillas** en Inicio → nombre → **Guardar**.
- **Usarla:** Archivo › Nuevo desde plantilla…, o **Plantillas** en Inicio → **Usar**. Si acabas de crear una canción en la
  biblioteca, la plantilla entra en esa canción.
- **Compartirla:** copia su carpeta (la que tiene `plantilla.json`) en la carpeta `templates` de otro AllForOne. Los archivos que
  usen sus instrumentos o efectos van dentro, en `Audios`.
