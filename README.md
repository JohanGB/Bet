# Probabilidades en partidos de fútbol

Modelos de probabilidad para 1X2, goles, ambos marcan, córners y tarjetas, evaluados con un
protocolo escrito antes de ver resultados. **No es asesoría de apuestas.**

## Resultado

En 3.504 partidos de 2024-25 y 2025-26 que los modelos no habían usado, con el plan fijado antes:

| mercado | mejora frente a las frecuencias de la liga | veredicto |
|---|---|---|
| Quién gana (1X2) | 8,5 % | supera las frecuencias |
| Tarjetas | 6,1 % | supera las frecuencias |
| Córners | 2,0 % | supera las frecuencias |
| Más/menos 2,5 goles | 1,8 % | supera las frecuencias |
| Ambos marcan | 0,6 % | no confirmado |

No se comparó con el mercado. En córners, y en la mitad de tarjetas, la mejora viene de usar datos recientes y no de
conocer a los equipos ([análisis posterior](reports/analisis_posterior.md)).

## Documentos

- [Protocolo](docs/protocolo.md) (cerrado el 16-nov-2026) y [decisiones](docs/decisiones.md)
- [Fase 0: fuentes, cobertura y rival](docs/fase0_datos.md)
- [Fase 1: tabla de partidos y candado](docs/fase1_datos.md)
- [Fase 3: bases y Elo en desarrollo](reports/desarrollo_fase3.md)
- [Fases 4 y 5: escalera de modelos en desarrollo](reports/desarrollo_escalera.md)
- [Prerregistro de la prueba final](docs/prerregistro.md)
- **[Prueba final](reports/prueba_final.md)** y [análisis posterior](reports/analisis_posterior.md)
- [Estado](docs/estado.md)

```
pip install -r requirements.txt
python -m pytest -q
python -m fase0.cobertura
python -m fase0.contraste
PYTHONPATH=src python -m futbol.desarrollo   # unos 3 minutos
PYTHONPATH=src python -m futbol.escalera     # más de una hora la primera vez
```

Datos: [football-datasets](https://github.com/datasets/football-datasets) (PDDL 1.0, con origen en
football-data.co.uk) y [openfootball](https://github.com/openfootball) (dominio público).
Las páginas de Colombia en `data/raw/rsssf/` son de sus autores y de [RSSSF](https://rsssf.org/),
que permite copiarlas citándolos; cada archivo conserva sus créditos.
