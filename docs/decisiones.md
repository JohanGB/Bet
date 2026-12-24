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

## 23-dic-2026 (fases 2 y 3, escrito antes de correr la rejilla)

11. **Diebold-Mariano:** la corrección de Harvey-Leybourne-Newbold se usa con horizonte 1, que da el
    factor raíz((n − 1)/n), y t de Student con n − 1 grados. n es el número de fechas.
12. **Rejilla de Elo: 16 configuraciones**, lista cerrada (`futbol.desarrollo.REJILLA`):
    - 12 con ventaja de local de 65 puntos: K en {10, 20, 30}, pesar las goleadas {no, sí} y regresión
      entre temporadas en {0,1; 0,3};
    - 4 con K = 20 y regresión 0,3: ventaja de local en {40, 90} y pesar las goleadas {no, sí}.

    Gana la de menor log loss promedio en 2009-10 a 2023-24, con las cinco ligas juntas. Se publican todas.
13. **Peso de las goleadas:** 1 hasta un gol de diferencia, 1,5 con dos y (11 + d)/8 con tres o más.
14. **Ascendidos:** el que no tiene historia entra con el promedio de cómo terminaron su primer año los
    ascendidos anteriores. El que vuelve conserva su valoración, acercada a ese promedio con la misma
    regresión. En 2007-08 no hay ascendidos previos y se usa la media de la liga.
15. **Logística ordenada:** por liga, reestimada cada lunes con todo lo anterior salvo la primera
    temporada, en la que todos parten del mismo valor. La valoración sí se actualiza tras cada fecha.

## 23-dic-2026 (fase 4, escrito antes de correr la rejilla)

16. **Rejillas cerradas** (`futbol.escalera`). Sigma es la desviación del previo sobre ataque y defensa.
    - 2a, Poisson: sin ponderar por tiempo; sigma en {0,15; 0,25; 0,40}. 3 configuraciones.
    - 2b, Dixon-Coles: vida media en {180, 365, 730, 1460} días y las mismas sigmas. 12.
    - 3, córners y tarjetas: vida media en {365, 730, 1460} días y sigma en {0,05; 0,10; 0,20}, con
      Poisson y con binomial negativa. 18 por mercado.

    En cada mercado gana la configuración de menor log loss, y se publican todas.
17. **Dixon-Coles en dos pasos:** primero las esperanzas y luego la corrección de marcadores bajos, con las
    esperanzas fijas. Es una aproximación a estimarlo todo junto.
18. **La dispersión se estima sobre el total** de córners o tarjetas, no por equipo. Así recoge también que
    los conteos de los dos equipos suben o bajan juntos. Si no hay sobredispersión, queda Poisson.
19. **Ascendidos:** su previo se centra en el promedio de los ascendidos anteriores al cerrar su primer año.
    Hasta que jueguen en la temporada, entran con ese promedio.
20. **Comparaciones:** contra B0, Holm entre los peldaños del mercado. Cada peldaño se compara además con el
    último que haya avanzado, con p < 0,05. El orden es el del protocolo; en córners y tarjetas, primero
    Poisson y luego binomial negativa.
21. **Actualización semanal:** los modelos de conteo se reestiman cada lunes, así que un partido del sábado no
    ve lo jugado el miércoles anterior. Elo sí lo ve. Lo manda el protocolo y va en contra de los conteos.

## 23-dic-2026 (fase 5, escrito antes de correr la rejilla)

22. **Gradient boosting: 8 configuraciones por mercado.** Hojas en {4, 8}; árboles en {60, 150}; y dos
    puntos de partida: desde cero, o desde el pronóstico del peldaño anterior para aprender solo lo que
    falta. Lo demás queda fijo en `futbol.gbm` (tasa 0,06; 100 partidos por hoja como mínimo; 50 % de los
    insumos y 70 % de los partidos por árbol; L2 de 10).
23. **Una sola variante, sin cuotas.** El protocolo preveía otra con cuotas previas a T, pero la fase 0 no
    encontró cuotas con fecha válida. La altitud tampoco entra: no hay una fuente en el proyecto.
24. **Insumos**, todos de días anteriores: la diferencia de Elo, las esperanzas y el pronóstico de los
    ganadores de la fase 4, promedios de los últimos 5 y 20 partidos de cada equipo (goles, tiros, tiros al
    arco, córners, tarjetas y puntos, a favor y en contra), descanso, partidos jugados, si es ascendido, el
    mes, la liga y la frecuencia del evento en la liga durante el último año.
25. **Entrena desde 2008-09**, la primera temporada con pronósticos de los peldaños anteriores, con las cinco
    ligas juntas y cada lunes.
26. **Calibración posterior:** pendiente y sesgo por clase, reestimados cada lunes con los pronósticos
    anteriores del propio modelo. Empieza cuando hay 500; antes se publica sin calibrar.
27. **Referencia descriptiva:** la frecuencia de la liga en los últimos 365 días. No es rival ni cambia
    ningún veredicto; muestra cuánto de la mejora viene de usar datos recientes y no de conocer a los
    equipos. Se agregó **después** de ver la fase 4.

## 23-dic-2026 (fase 6, después de ver desarrollo y sin abrir la prueba)

28. **Tarjetas mejoró de golpe en la fase 5** (log loss de 0,6805 a 0,6715) y se revisó como posible fuga. El
    modelo pasa el detector con todos sus insumos. La mejora viene sobre todo de la diferencia de Elo y del
    momento de la temporada: los partidos parejos traen más tarjetas (4,45 de promedio en el quinto más
    parejo y 3,83 en el más desigual), y el modelo de conteo no lo tenía en cuenta.
29. **El sello compara la versión menor de Python** (3.13) y la versión exacta de las bibliotecas.

## 24-dic-2026 (fase 7)

30. **Aprobación:** el autor creó la etiqueta `prerregistro-final` sobre `c6b9cf7`. El candado verificó código, datos,
    configuración y versiones antes de abrir. Corrida única, sin errores; el resultado se guardó en git antes de leerlo.
31. **Union Berlin–Bochum** (14-dic-2024, 0-2 asignado) entró en la prueba. Debió salir según el punto 4, y no se vio
    antes porque los resultados estaban cerrados. No se repite la prueba; sin él los veredictos no cambian.
