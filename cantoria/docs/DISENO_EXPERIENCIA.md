# UX-01 · Diseño antes de implementar · Cantoria

## Qué hace la persona

Abre Cantoria, elige una práctica comprensible, escucha una frase, canta y recibe una indicación útil. La primera pantalla facilita ese recorrido. Ajustes del equipo, informes técnicos y exportación son herramientas secundarias.

## Estructura visual

Una ventana con navegación lateral: Inicio, Aprender, Canciones, Mi voz y Progreso. Abajo, Configuración. Cabecera limpia con título de la página y estado de entrada. Superficies carbón, texto marfil, acento lima para la acción principal y lila para las notas objetivo. Una acción principal por estado, botones de al menos 40 px y texto de 14–16 px.

### Inicio
Título «Dale espacio a tu voz». Bloque principal «Empieza con una frase sencilla», explicación de una línea y botón «Empezar a cantar». Tres accesos: Calentar, Afinar y Escuchar mi voz. El estado del micrófono muestra solo lo comprobado; acceso «Probar mi voz». No hay puntuaciones ni rachas inventadas.

### Aprender
Biblioteca agrupada en Preparar la voz, Afinación y oído, Control vocal, Musicalidad y Expresión. Todos los módulos anteriores siguen accesibles por su nombre. Cada tarjeta explica qué se practica y lleva a la lección. La selección inicial es una frase sencilla de afinación.

### Práctica
Tres pasos visibles: Escucha → Canta → Revisa. Instrucción corta, pista de notas grande, voz real superpuesta y una indicación central: todavía sin señal, sube un poco, baja un poco o mantén esa nota. Acción principal cambia de «Escuchar la frase» a «Cantar ahora» y después «Repetir». «Detener» siempre disponible. Tempo, tono, vueltas, límites y MIDI viven en «Personalizar práctica».

### Resultado
Un mensaje sobre lo observado y una acción siguiente. Afinación/cobertura solo con señal medida; sin señal, «No pudimos oír tu voz» y acceso a probar entrada, sin guardar una puntuación. Prácticas técnicas guiadas terminan con invitación a autoescucha y no certifican técnica. Cada resultado conserva acceso a la toma real.

### Mi voz
Abrir una grabación → elegir uno de sus tramos → escuchar y ver la curva. El archivo reciente es accesible con un clic. Frecuencias, RMS, FFT y JSON quedan en detalles opcionales. Las letras, base y melodía de práctica se agrupan en Canciones.

### Configuración
Botón «Usar configuración guardada» y «Probar mi voz». Las opciones avanzadas revelan controlador, entrada, salida, canal y compensación. «Entrada abierta» no significa «Voz detectada»: se comprueba el nivel real y se distingue silencio de señal. Ninguna prueba se guarda como lección completada.

## Correspondencia funcional

| Acción visible | Función real reutilizada |
|---|---|
| Escuchar la frase / Cantar ahora | Síntesis C++ / captura ASIO-WASAPI y YIN existentes |
| Curva y corrección | Ventanas reales de altura y objetivo temporal del ejercicio |
| Personalizar | Generador paramétrico, zona cómoda, tempo y exportación MIDI |
| Mi voz | Lector nativo incluido WAV float64, agrupación de actividad y reproducción |
| Canciones | Base local, LRC y melodía MIDI monofónica existentes |
| Progreso | SQLite existente, resultados reales y actividad guiada |

## Criterios de aceptación

El inicio no muestra ASIO, RMS, FFT, MIDI ni formularios técnicos. Inicio→práctica requiere una elección. Escuchar y cantar tienen estados diferentes, con un mensaje claro. La falta de señal permite recuperar el flujo sin puntuar. Navegar detiene reproducción/captura. Todas las funciones existentes conservan una ruta visible; no hay controles decorativos. Se revisan capturas a tamaño normal y mínimo y una grabación real, además de pruebas del motor. AFO permanece independiente y sin cambios.
