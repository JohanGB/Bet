# Fase 3: bases y Elo en desarrollo

> No es asesoría de apuestas. Son cifras de **desarrollo**: sirven para elegir, no para concluir. La del ganador es optimista, porque se escogió sobre estos mismos partidos. Las temporadas 2024-25 y 2025-26 siguen cerradas.

27.213 partidos de cinco ligas, 2009-10 a 2023-24. Cada uno se pronosticó solo con lo jugado hasta el día anterior. Generado por `python -m futbol.desarrollo`.

## Quién gana (1X2)

| modelo | log loss | Brier | RPS |
|---|---|---|---|
| B0, frecuencias de la liga | 1,0674 | 0,6451 | 0,2280 |
| Elo (K=10 local=65 goles=sí regresión=0.1) | 0,9867 | 0,5881 | 0,2006 |

Elo mejora el log loss un **7,6 %** frente a B0 (Diebold-Mariano unilateral, p menor que 0,0001, 2.692 fechas). **Elo avanza al peldaño siguiente.**

Pendiente de calibración (ideal 1, se acepta de 0,8 a 1,2): local 0,90; empate 0,83; visitante 0,94.

![Fiabilidad de Elo](figuras/fiabilidad_elo.png)

- La ganadora quedó en el borde de la rejilla en K y la regresión: podría haber un valor mejor por fuera. La rejilla era cerrada y no se amplía después de ver el resultado.
- Una pendiente menor que 1 indica exceso de confianza: los favoritos ganan algo menos de lo que dice el modelo.

| liga | B0 | Elo |
|---|---|---|
| Inglaterra | 1,0636 | 0,9724 |
| España | 1,0587 | 0,9677 |
| Italia | 1,0733 | 0,9817 |
| Alemania | 1,0673 | 1,0010 |
| Francia | 1,0743 | 1,0146 |
| Temporadas con partidos sin público (2019-20 y 2020-21) | 1,0830 | 1,0019 |

## Rejilla completa de Elo

| K | ventaja de local | pesa goleadas | regresión | log loss |
|---|---|---|---|---|
| 10 | 65 | sí | 0,1 | 0,98675 |
| 20 | 65 | sí | 0,1 | 0,98725 |
| 10 | 65 | sí | 0,3 | 0,98731 |
| 10 | 65 | no | 0,1 | 0,98821 |
| 20 | 65 | no | 0,1 | 0,98828 |
| 20 | 90 | sí | 0,3 | 0,98876 |
| 10 | 65 | no | 0,3 | 0,98878 |
| 20 | 65 | sí | 0,3 | 0,98880 |
| 20 | 40 | sí | 0,3 | 0,98882 |
| 30 | 65 | sí | 0,1 | 0,98968 |
| 20 | 90 | no | 0,3 | 0,98992 |
| 20 | 65 | no | 0,3 | 0,99003 |
| 20 | 40 | no | 0,3 | 0,99012 |
| 30 | 65 | no | 0,1 | 0,99044 |
| 30 | 65 | sí | 0,3 | 0,99142 |
| 30 | 65 | no | 0,3 | 0,99242 |

## La vara de los otros mercados (B0)

Es lo que tendrán que superar los modelos de las fases 4 y 5.

| mercado | partidos | frecuencia de «más» o «sí» | log loss | Brier |
|---|---|---|---|---|
| Más/menos goles | 27.213 | 51,8 % | 0,6914 | 0,4983 |
| Ambos marcan | 27.213 | 52,5 % | 0,6913 | 0,4982 |
| Córners | 27.213 | 49,1 % | 0,6922 | 0,4991 |
| Tarjetas | 27.212 | 50,2 % | 0,6906 | 0,4974 |

Como referencia, decir siempre 50 % da un log loss de 0,6931.

## Log loss de 1X2 por temporada

| temporada | B0 | Elo |
|---|---|---|
| 2009-10 | 1,0540 | 0,9854 |
| 2010-11 | 1,0567 | 1,0164 |
| 2011-12 | 1,0613 | 1,0020 |
| 2012-13 | 1,0654 | 0,9839 |
| 2013-14 | 1,0587 | 0,9658 |
| 2014-15 | 1,0715 | 0,9909 |
| 2015-16 | 1,0718 | 0,9986 |
| 2016-17 | 1,0496 | 0,9442 |
| 2017-18 | 1,0673 | 0,9659 |
| 2018-19 | 1,0700 | 0,9844 |
| 2019-20 | 1,0716 | 0,9944 |
| 2020-21 | 1,0938 | 1,0090 |
| 2021-22 | 1,0790 | 0,9925 |
| 2022-23 | 1,0636 | 0,9913 |
| 2023-24 | 1,0776 | 0,9765 |
