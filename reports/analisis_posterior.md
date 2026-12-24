# Análisis posterior (no confirmatorio)

Hecho el 24-dic-2026, **después** de ver la prueba final. No cambia ningún veredicto de
[`prueba_final.md`](prueba_final.md). Se genera con `python analisis/posterior.py`.

## ¿Cuánto viene de conocer a los equipos y cuánto de usar datos recientes?

B0 promedia todo desde 2006-07. Si una liga cambia, B0 se queda atrás y cualquier modelo que mire lo reciente le
gana. Aquí el modelo se compara con algo más exigente: la frecuencia de la liga en los últimos 365 días.

| mercado | B0 | último año | modelo | mejora frente al último año | p |
|---|---|---|---|---|---|
| Quién gana (1X2) | 1,0763 | 1,0769 | 0,9847 | 8,56 % | < 0,0001 |
| Más/menos 2,5 goles | 0,6893 | 0,6880 | 0,6771 | 1,58 % | 0,0006 |
| Ambos marcan | 0,6900 | 0,6887 | 0,6861 | 0,38 % | 0,1329 |
| Córners | 0,6861 | 0,6782 | 0,6725 | 0,84 % | 0,2042 |
| Tarjetas | 0,6911 | 0,6684 | 0,6489 | 2,91 % | 0,0093 |

- **1X2, goles y tarjetas:** la ventaja se mantiene frente a lo reciente. En tarjetas baja de 6,1 % a 2,9 %, dentro
  de lo visto en desarrollo: la otra mitad se debe a que hoy se muestran menos tarjetas en Italia y España.
- **Córners:** supera a B0, que era la vara fijada, pero no se distingue de la frecuencia del último año
  (p = 0,20). Gran parte de su mejora es que en Italia hay menos córners que antes.
- **Ambos marcan:** no supera ni a B0 ni a lo reciente.

Los valores p de esta tabla no llevan corrección por comparaciones múltiples.

## Un partido con resultado asignado

Union Berlin–Bochum (14-dic-2024) aparece 0-2, asignado, y sin estadísticas. El protocolo manda excluir estos
partidos o usar el marcador de la cancha, y no se detectó antes porque de la prueba solo se contaban filas y vacíos. La
prueba no se repite. Sin ese partido, los cinco veredictos son los mismos.
