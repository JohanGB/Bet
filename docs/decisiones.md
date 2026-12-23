# Decisiones

Cambios y precisiones posteriores al cierre del protocolo, con fecha y motivo.

## 23-dic-2026 (fase 0, antes de correr ningún modelo)

1. **Rival B0 en todas las ligas y mercados.** Las cuotas no cumplen el 95 % con recogida antes de T
   y a 48 h o menos. No es un cambio: es la regla de la sección 5 del protocolo aplicada.
2. **Desarrollo desde 2006-07** en las cinco ligas y todos los mercados, para que todos se comparen
   sobre el mismo periodo. Es la primera temporada con todas las variables.
3. **Convención de tarjetas:** se suman amarillas y rojas tal como las trae la fuente. Según sus
   notas, en Inglaterra una expulsión por doble amarilla no cuenta la primera amarilla y en el resto
   sí. No se puede corregir, porque la fuente no separa las rojas por doble amarilla. Las líneas y
   las bases son por liga, así que la comparación entre modelos no se afecta; el promedio de
   tarjetas de Inglaterra no es comparable con el de las demás.
4. **Partidos no jugados o suspendidos:** el protocolo cuenta los 90 minutos, así que salen de todos
   los mercados Cagliari–Roma (23-sep-2012) y Bastia–Lyon (16-abr-2017), ambos con 0-3 asignado y
   sin estadísticas. En Verona–Roma (19-sep-2020) vale el 0-0 de la cancha.
5. **Roma–Juventus (2-mar-2015)** no trae tarjetas: sale solo de ese mercado.
6. **Árbitro fuera** de los modelos (solo Inglaterra lo trae completo).
7. **Colombia no entra.** Se descargó RSSSF (2017 a 2026) y se aplicó la regla escrita antes: faltan
   los partidos de las dos temporadas de prueba (4 de 2025 y 14 de 2026). Córners y tarjetas ya
   estaban fuera: no hay fuente gratuita y permitida. El proyecto sigue con las cinco ligas europeas.

## 23-dic-2026 (fase 1, antes de correr ningún modelo)

8. **Línea central con mediana entera.** El protocolo pide la terminada en ,5 más cercana a la mediana,
   y con una mediana entera hay dos a la misma distancia. Se toma la que parte los partidos más cerca
   de la mitad. Las líneas quedaron fijas en `config/lineas.json`.
9. **Corte T sin hora de inicio.** La fuente no trae la hora. Se usa todo lo jugado hasta el día
   anterior. Un partido que empezó muy tarde ese día pudo terminar después de las 23:59; el efecto es
   mínimo y no involucra a los equipos del partido pronosticado, que no juegan dos días seguidos.
10. **Los nombres de equipos** se leyeron también de las temporadas de prueba, para tener la identidad
    completa. Un calendario no es un resultado.
