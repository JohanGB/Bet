# Prueba final

> No es asesoría de apuestas. No se comparó con el mercado: no hay cuotas gratuitas con fecha válida.

Corrida única sobre 2024-25 y 2025-26: 3.504 partidos que ningún modelo había usado. El plan se fijó antes en [`docs/prerregistro.md`](../docs/prerregistro.md). Los resultados de esas temporadas son públicos: no es una muestra ciega.

| mercado | modelo | log loss B0 | log loss modelo | mejora | p (Holm) | veredicto |
|---|---|---|---|---|---|---|
| Quién gana (1X2) | 4. Gradient boosting | 1,0763 | 0,9847 | 8,51 % | < 0,0001 | **supera las frecuencias** |
| Más/menos 2,5 goles | 4. Gradient boosting | 0,6893 | 0,6771 | 1,76 % | 0,0232 | **supera las frecuencias** |
| Ambos marcan | 2b. Dixon-Coles | 0,6900 | 0,6861 | 0,57 % | 0,1780 | **no confirmado** |
| Córners | 3. Binomial negativa | 0,6861 | 0,6725 | 1,98 % | 0,0374 | **supera las frecuencias** |
| Tarjetas | 4. Gradient boosting | 0,6911 | 0,6489 | 6,10 % | < 0,0001 | **supera las frecuencias** |

Éxito = log loss menor que el de B0 y p ajustado < 0,05. Cualquier otra cosa es «no confirmado».

## Calibración

| mercado | pendiente (ideal 1) |
|---|---|
| Quién gana (1X2) | 1,06 / 0,97 / 1,00 |
| Más/menos 2,5 goles | 0,95 |
| Ambos marcan | 0,72 |
| Córners | 0,98 |
| Tarjetas | 1,15 |

## Por liga y temporada (descriptivo, sin veredicto)

### Quién gana (1X2)

| | partidos | B0 | modelo |
|---|---|---|---|
| Alemania | 612 | 1,0820 | 0,9891 |
| España | 760 | 1,0595 | 0,9699 |
| Francia | 612 | 1,0614 | 0,9822 |
| Inglaterra | 760 | 1,0829 | 1,0074 |
| Italia | 760 | 1,0937 | 0,9752 |
| 2024-25 | 1.752 | 1,0806 | 0,9814 |
| 2025-26 | 1.752 | 1,0719 | 0,9879 |

### Más/menos 2,5 goles

| | partidos | B0 | modelo |
|---|---|---|---|
| Alemania | 612 | 0,6693 | 0,6470 |
| España | 760 | 0,6931 | 0,6777 |
| Francia | 612 | 0,6999 | 0,6779 |
| Inglaterra | 760 | 0,6887 | 0,6847 |
| Italia | 760 | 0,6934 | 0,6926 |
| 2024-25 | 1.752 | 0,6905 | 0,6746 |
| 2025-26 | 1.752 | 0,6880 | 0,6797 |

### Ambos marcan

| | partidos | B0 | modelo |
|---|---|---|---|
| Alemania | 612 | 0,6771 | 0,6747 |
| España | 760 | 0,6918 | 0,6868 |
| Francia | 612 | 0,6929 | 0,6888 |
| Inglaterra | 760 | 0,6898 | 0,6839 |
| Italia | 760 | 0,6965 | 0,6945 |
| 2024-25 | 1.752 | 0,6905 | 0,6847 |
| 2025-26 | 1.752 | 0,6895 | 0,6875 |

### Córners

| | partidos | B0 | modelo |
|---|---|---|---|
| Alemania | 611 | 0,6927 | 0,6902 |
| España | 760 | 0,6994 | 0,6778 |
| Francia | 612 | 0,6900 | 0,6931 |
| Inglaterra | 760 | 0,6930 | 0,6898 |
| Italia | 760 | 0,6575 | 0,6190 |
| 2024-25 | 1.751 | 0,6876 | 0,6750 |
| 2025-26 | 1.752 | 0,6846 | 0,6700 |

### Tarjetas

| | partidos | B0 | modelo |
|---|---|---|---|
| Alemania | 611 | 0,6884 | 0,6823 |
| España | 760 | 0,6621 | 0,6161 |
| Francia | 612 | 0,6871 | 0,6592 |
| Inglaterra | 760 | 0,7100 | 0,6700 |
| Italia | 760 | 0,7065 | 0,6256 |
| 2024-25 | 1.751 | 0,6924 | 0,6501 |
| 2025-26 | 1.752 | 0,6898 | 0,6477 |

## Líneas secundarias y conteo completo (descriptivo)

| conteo | línea de abajo | línea de arriba | conteo completo |
|---|---|---|---|
| Más/menos 2,5 goles | 0,5285 | 0,5990 | 1,8648 |
| Córners | 0,6731 | 0,6173 | 2,6173 |
| Tarjetas | 0,6067 | 0,5938 | 2,1644 |
