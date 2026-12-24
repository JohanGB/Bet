# Probabilidades en partidos de fútbol

**Español** · [English](README.en.md) · [Ficha en el portafolio](https://johangb.github.io/proyectos/futbol.html)

[![pruebas](https://github.com/JohanGB/futbol/actions/workflows/pruebas.yml/badge.svg)](https://github.com/JohanGB/futbol/actions/workflows/pruebas.yml) [![pronosticos](https://github.com/JohanGB/futbol/actions/workflows/pronosticos.yml/badge.svg)](https://github.com/JohanGB/futbol/actions/workflows/pronosticos.yml)

**[Ver los pronósticos de los próximos partidos](https://johangb.github.io/demo/futbol.html)**

![La historia del proyecto: qué es, cómo funciona y a qué se llegó](docs/historia.png)

Modelo predictivo para las primeras divisiones de Inglaterra, España, Italia, Alemania y Francia. Da la probabilidad de
quién gana, de más de 2,5 goles, de que ambos marquen, y de córners y tarjetas. **No es asesoría de apuestas.**

## Qué pronostica hoy

Dos veces por semana, una [tarea automática](.github/workflows/pronosticos.yml) trae el calendario y los marcadores,
pronostica el siguiente partido de cada equipo y califica los que ya se jugaron:

- [`reports/pronosticos.md`](reports/pronosticos.md): los pronósticos y cómo van.
- [`pronosticos/registro.csv`](pronosticos/registro.csv): cada pronóstico, con la fecha en que se hizo y hasta cuándo llegaban
  los resultados. Desde el día del partido la fila no cambia; el historial de git lo demuestra.

Usa los mismos modelos que pasaron la prueba final, protegidos con sus huellas SHA-256: si algo de ellos cambia, no corre.

**Límite importante: los datos llegan con retraso.** La fuente abierta de la temporada en curso trae solo goles y, al 24-dic-2026, resultados
hasta el 20-sep-2026. Medido en 443 partidos de diez temporadas con ese mismo retraso
([`analisis/retraso.py`](analisis/retraso.py)): al decir quién gana, la ventaja sobre las frecuencias baja apenas de 9,8 % a
9,0 %; en más de 2,5 goles baja de 1,7 % a 0,5 % y ya no se distingue de ellas. Los pronósticos se rehacen, hasta el día anterior al partido, en cuanto llegan resultados nuevos.
Córners y tarjetas no se pronostican en vivo, porque esa fuente no permitiría calificarlos.

## Resultado de la prueba final

En 3.504 partidos de 2024-25 y 2025-26 que los modelos no habían usado, con el plan fijado antes y una sola corrida:

| mercado | mejora frente a las frecuencias de la liga | veredicto |
|---|---|---|
| Quién gana (1X2) | 8,5 % | supera las frecuencias |
| Tarjetas | 6,1 % | supera las frecuencias |
| Córners | 2,0 % | supera las frecuencias |
| Más/menos 2,5 goles | 1,8 % | supera las frecuencias |
| Ambos marcan | 0,6 % | no confirmado |

La mejora es en log loss. No se comparó con el mercado de apuestas. Un [análisis posterior](reports/analisis_posterior.md)
muestra que cerca de la mitad de la mejora en tarjetas viene de usar datos recientes, y que en córners no se distingue
de usar solo las frecuencias del último año.

En los 250 partidos ya jugados de 2026-27, reconstruidos con lo que se sabía antes de cada uno, el modelo también quedó
por delante en quién gana (0,978 frente a 1,076). Es un repaso, no una prueba formal.

## Cómo está hecho

1. Una tabla única de partidos y un corte: cada pronóstico usa solo lo conocido el día anterior.
2. Una escalera de modelos, de lo simple a lo complejo: frecuencias, Elo, Poisson, Dixon-Coles, binomial negativa y
   gradient boosting con calibración. Uno más complejo solo avanza si le gana al anterior con significancia.
3. Un detector de fugas, probado con nueve fugas sembradas a propósito: las atrapa todas.
4. Prerregistro, sello con huellas y prueba final única.

## Documentos

- [Protocolo](docs/protocolo.md) (cerrado el 16-nov-2026) y [decisiones](docs/decisiones.md)
- [Fase 0: fuentes, cobertura y rival](docs/fase0_datos.md) y [fase 1: tabla de partidos y candado](docs/fase1_datos.md)
- [Fase 3: bases y Elo](reports/desarrollo_fase3.md) y [fases 4 y 5: escalera de modelos](reports/desarrollo_escalera.md)
- [Prerregistro](docs/prerregistro.md), **[prueba final](reports/prueba_final.md)** y [análisis posterior](reports/analisis_posterior.md)
- [Estado](docs/estado.md)

## Correrlo

```
pip install -r requirements-final.txt pytest        # Python 3.13
python -m pytest -q
PYTHONPATH=src python -m pronosticos.correr         # unos 12 minutos cuando hay algo nuevo
PYTHONPATH=src python -m futbol.escalera            # más de una hora la primera vez
```

## Licencia y datos

Código con licencia [MIT](LICENSE). Datos: [football-datasets](https://github.com/datasets/football-datasets) (PDDL 1.0,
con origen en football-data.co.uk) y [openfootball](https://github.com/openfootball) (dominio público). Las páginas de
Colombia en `data/raw/rsssf/` son de sus autores y de [RSSSF](https://rsssf.org/), que permite copiarlas citándolos;
cada archivo conserva sus créditos.
