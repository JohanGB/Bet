# Estado

**Fase 0 (fuentes): cerrada para Europa, abierta para Colombia.** 23-dic-2026.

- Entran las cinco ligas europeas en los cinco mercados: 18 temporadas de desarrollo y 2 de prueba.
- Rival: B0 en todo. Ninguna liga llega al 95 % de cuotas válidas antes de T.
- Datos: 158 archivos en `data/raw/` con SHA-256; 27 pruebas en verde.
- No se ha corrido ningún modelo ni mirado resultados de 2024-25 y 2025-26.

**Falta para cerrar la fase 0:** lanzar a mano «colombia» en la pestaña Actions (o correr
`python -m fase0.descargar_colombia` en el PC), revisar la rama `datos-rsssf` y decidir si Colombia
entra con la regla de `docs/fase0_datos.md`.

**Sigue:** fase 1 (tabla única, identidad de equipos, corte T, líneas y candado de partición).
