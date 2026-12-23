# Escalera de modelos en desarrollo

> No es asesoría de apuestas. Son cifras de **desarrollo**: sirven para elegir, no para concluir. La de cada ganador es optimista, porque se escogió sobre estos mismos partidos. Las temporadas 2024-25 y 2025-26 siguen cerradas.

2009-10 a 2023-24, cinco ligas. Generado por `python -m futbol.escalera`. Menor log loss es mejor.

| mercado | campeón | B0 | solo datos recientes | campeón | mejora |
|---|---|---|---|---|---|
| Quién gana (1X2) | 4. Gradient boosting | 1,0674 | 1,0680 | 0,9824 | 7,96 % |
| Más/menos 2,5 goles | 4. Gradient boosting | 0,6914 | 0,6897 | 0,6789 | 1,82 % |
| Ambos marcan | 2b. Dixon-Coles | 0,6913 | 0,6914 | 0,6881 | 0,47 % |
| Córners | 3. Binomial negativa | 0,6922 | 0,6882 | 0,6813 | 1,58 % |
| Tarjetas | 4. Gradient boosting | 0,6906 | 0,6892 | 0,6715 | 2,77 % |

«Solo datos recientes» es la frecuencia de la liga en el último año, sin mirar los equipos. No es rival: muestra cuánto de la mejora no viene de conocerlos.

![Calibración de los campeones](figuras/fiabilidad_campeones.png)

## Quién gana (1X2)

27.213 partidos. B0: 1,0674.

| peldaño | mejor configuración | log loss | p frente a B0 (Holm) | p frente al anterior | calibración | resultado |
|---|---|---|---|---|---|---|
| 1. Elo | K=10 local=65 goles=sí regresión=0.1 | 0,9867 | < 0,0001 | — | 0,90 / 0,83 / 0,94 | avanza |
| 2a. Poisson | sin ponderar, sigma 0.25 | 0,9968 | < 0,0001 | 1,0000 (1. Elo) | 1,07 / 1,07 / 1,11 | no avanza: no supera al anterior |
| 2b. Dixon-Coles | vida media 365 días, sigma 0.4 | 0,9856 | < 0,0001 | 0,0188 (1. Elo) | 1,06 / 1,01 / 1,09 | avanza |
| 4. Gradient boosting | 4 hojas, 60 árboles, sobre el peldaño anterior | 0,9824 | < 0,0001 | 0,0002 (2b. Dixon-Coles) | 1,04 / 0,95 / 1,03 | avanza |

## Más/menos 2,5 goles

27.213 partidos. B0: 0,6914.

| peldaño | mejor configuración | log loss | p frente a B0 (Holm) | p frente al anterior | calibración | resultado |
|---|---|---|---|---|---|---|
| 2a. Poisson | sin ponderar, sigma 0.15 | 0,6849 | < 0,0001 | — | 0,84 | avanza |
| 2b. Dixon-Coles | vida media 365 días, sigma 0.15 | 0,6801 | < 0,0001 | < 0,0001 (2a. Poisson) | 1,08 | avanza |
| 4. Gradient boosting | 4 hojas, 60 árboles, sobre el peldaño anterior | 0,6789 | < 0,0001 | 0,0003 (2b. Dixon-Coles) | 1,07 | avanza |

## Ambos marcan

27.213 partidos. B0: 0,6913.

| peldaño | mejor configuración | log loss | p frente a B0 (Holm) | p frente al anterior | calibración | resultado |
|---|---|---|---|---|---|---|
| 2a. Poisson | sin ponderar, sigma 0.15 | 0,6903 | 0,2040 | — | 0,71 | descartado: no supera a B0 |
| 2b. Dixon-Coles | vida media 730 días, sigma 0.15 | 0,6881 | 0,0013 | — | 0,86 | avanza |
| 4. Gradient boosting | 4 hojas, 60 árboles, sobre el peldaño anterior | 0,6880 | < 0,0001 | 0,3129 (2b. Dixon-Coles) | 1,11 | no avanza: no supera al anterior |

## Córners

27.213 partidos. B0: 0,6922.

| peldaño | mejor configuración | log loss | p frente a B0 (Holm) | p frente al anterior | calibración | resultado |
|---|---|---|---|---|---|---|
| 3. Poisson del total | vida media 365 días, sigma 0.1 | 0,6816 | < 0,0001 | — | 0,87 | avanza |
| 3. Binomial negativa | vida media 365 días, sigma 0.1 | 0,6813 | < 0,0001 | 0,0015 (3. Poisson del total) | 0,92 | avanza |
| 4. Gradient boosting | 4 hojas, 60 árboles, sobre el peldaño anterior | 0,6811 | < 0,0001 | 0,1395 (3. Binomial negativa) | 0,96 | no avanza: no supera al anterior |

## Tarjetas

27.212 partidos. B0: 0,6906.

| peldaño | mejor configuración | log loss | p frente a B0 (Holm) | p frente al anterior | calibración | resultado |
|---|---|---|---|---|---|---|
| 3. Poisson del total | vida media 365 días, sigma 0.2 | 0,6805 | < 0,0001 | — | 0,85 | avanza |
| 3. Binomial negativa | vida media 365 días, sigma 0.2 | 0,6805 | < 0,0001 | 0,1923 (3. Poisson del total) | 0,87 | no avanza: no supera al anterior |
| 4. Gradient boosting | 4 hojas, 150 árboles, sobre el peldaño anterior | 0,6715 | < 0,0001 | < 0,0001 (3. Poisson del total) | 1,06 | avanza |

Calibración: pendiente ideal 1, se acepta de 0,8 a 1,2. En 1X2, local / empate / visitante.

## Todas las configuraciones

### Quién gana (1X2)

| peldaño | configuración | log loss |
|---|---|---|
| 1. Elo | K=10 local=65 goles=sí regresión=0.1 | 0,98675 |
| 1. Elo | K=20 local=65 goles=sí regresión=0.1 | 0,98725 |
| 1. Elo | K=10 local=65 goles=sí regresión=0.3 | 0,98731 |
| 1. Elo | K=10 local=65 goles=no regresión=0.1 | 0,98821 |
| 1. Elo | K=20 local=65 goles=no regresión=0.1 | 0,98828 |
| 1. Elo | K=20 local=90 goles=sí regresión=0.3 | 0,98876 |
| 1. Elo | K=10 local=65 goles=no regresión=0.3 | 0,98878 |
| 1. Elo | K=20 local=65 goles=sí regresión=0.3 | 0,98880 |
| 1. Elo | K=20 local=40 goles=sí regresión=0.3 | 0,98882 |
| 1. Elo | K=30 local=65 goles=sí regresión=0.1 | 0,98968 |
| 1. Elo | K=20 local=90 goles=no regresión=0.3 | 0,98992 |
| 1. Elo | K=20 local=65 goles=no regresión=0.3 | 0,99003 |
| 1. Elo | K=20 local=40 goles=no regresión=0.3 | 0,99012 |
| 1. Elo | K=30 local=65 goles=no regresión=0.1 | 0,99044 |
| 1. Elo | K=30 local=65 goles=sí regresión=0.3 | 0,99142 |
| 1. Elo | K=30 local=65 goles=no regresión=0.3 | 0,99242 |
| 2a. Poisson | sin ponderar, sigma 0.25 | 0,99683 |
| 2a. Poisson | sin ponderar, sigma 0.4 | 0,99726 |
| 2a. Poisson | sin ponderar, sigma 0.15 | 0,99753 |
| 2b. Dixon-Coles | vida media 365 días, sigma 0.4 | 0,98557 |
| 2b. Dixon-Coles | vida media 365 días, sigma 0.25 | 0,98682 |
| 2b. Dixon-Coles | vida media 180 días, sigma 0.4 | 0,98710 |
| 2b. Dixon-Coles | vida media 730 días, sigma 0.4 | 0,98749 |
| 2b. Dixon-Coles | vida media 730 días, sigma 0.25 | 0,98779 |
| 2b. Dixon-Coles | vida media 180 días, sigma 0.25 | 0,99031 |
| 2b. Dixon-Coles | vida media 1460 días, sigma 0.25 | 0,99056 |
| 2b. Dixon-Coles | vida media 1460 días, sigma 0.4 | 0,99066 |
| 2b. Dixon-Coles | vida media 730 días, sigma 0.15 | 0,99203 |
| 2b. Dixon-Coles | vida media 1460 días, sigma 0.15 | 0,99278 |
| 2b. Dixon-Coles | vida media 365 días, sigma 0.15 | 0,99523 |
| 2b. Dixon-Coles | vida media 180 días, sigma 0.15 | 1,00529 |
| 4. Gradient boosting | 4 hojas, 60 árboles, sobre el peldaño anterior | 0,98245 |
| 4. Gradient boosting | 4 hojas, 60 árboles, desde cero | 0,98260 |
| 4. Gradient boosting | 8 hojas, 60 árboles, sobre el peldaño anterior | 0,98311 |
| 4. Gradient boosting | 8 hojas, 60 árboles, desde cero | 0,98328 |
| 4. Gradient boosting | 4 hojas, 150 árboles, desde cero | 0,98352 |
| 4. Gradient boosting | 4 hojas, 150 árboles, sobre el peldaño anterior | 0,98407 |
| 4. Gradient boosting | 8 hojas, 150 árboles, desde cero | 0,98665 |
| 4. Gradient boosting | 8 hojas, 150 árboles, sobre el peldaño anterior | 0,98721 |

### Más/menos 2,5 goles

| peldaño | configuración | log loss |
|---|---|---|
| 2a. Poisson | sin ponderar, sigma 0.15 | 0,68488 |
| 2a. Poisson | sin ponderar, sigma 0.25 | 0,68577 |
| 2a. Poisson | sin ponderar, sigma 0.4 | 0,68668 |
| 2b. Dixon-Coles | vida media 365 días, sigma 0.15 | 0,68009 |
| 2b. Dixon-Coles | vida media 365 días, sigma 0.25 | 0,68066 |
| 2b. Dixon-Coles | vida media 730 días, sigma 0.15 | 0,68067 |
| 2b. Dixon-Coles | vida media 180 días, sigma 0.15 | 0,68111 |
| 2b. Dixon-Coles | vida media 180 días, sigma 0.25 | 0,68132 |
| 2b. Dixon-Coles | vida media 730 días, sigma 0.25 | 0,68140 |
| 2b. Dixon-Coles | vida media 1460 días, sigma 0.15 | 0,68200 |
| 2b. Dixon-Coles | vida media 365 días, sigma 0.4 | 0,68230 |
| 2b. Dixon-Coles | vida media 730 días, sigma 0.4 | 0,68254 |
| 2b. Dixon-Coles | vida media 1460 días, sigma 0.25 | 0,68279 |
| 2b. Dixon-Coles | vida media 1460 días, sigma 0.4 | 0,68378 |
| 2b. Dixon-Coles | vida media 180 días, sigma 0.4 | 0,68403 |
| 4. Gradient boosting | 4 hojas, 60 árboles, sobre el peldaño anterior | 0,67887 |
| 4. Gradient boosting | 8 hojas, 60 árboles, sobre el peldaño anterior | 0,67893 |
| 4. Gradient boosting | 4 hojas, 60 árboles, desde cero | 0,67940 |
| 4. Gradient boosting | 4 hojas, 150 árboles, sobre el peldaño anterior | 0,67968 |
| 4. Gradient boosting | 8 hojas, 60 árboles, desde cero | 0,67971 |
| 4. Gradient boosting | 4 hojas, 150 árboles, desde cero | 0,67991 |
| 4. Gradient boosting | 8 hojas, 150 árboles, sobre el peldaño anterior | 0,68075 |
| 4. Gradient boosting | 8 hojas, 150 árboles, desde cero | 0,68118 |

### Ambos marcan

| peldaño | configuración | log loss |
|---|---|---|
| 2a. Poisson | sin ponderar, sigma 0.15 | 0,69034 |
| 2a. Poisson | sin ponderar, sigma 0.25 | 0,69113 |
| 2a. Poisson | sin ponderar, sigma 0.4 | 0,69184 |
| 2b. Dixon-Coles | vida media 730 días, sigma 0.15 | 0,68810 |
| 2b. Dixon-Coles | vida media 365 días, sigma 0.15 | 0,68820 |
| 2b. Dixon-Coles | vida media 365 días, sigma 0.25 | 0,68840 |
| 2b. Dixon-Coles | vida media 730 días, sigma 0.25 | 0,68855 |
| 2b. Dixon-Coles | vida media 1460 días, sigma 0.15 | 0,68855 |
| 2b. Dixon-Coles | vida media 180 días, sigma 0.25 | 0,68904 |
| 2b. Dixon-Coles | vida media 180 días, sigma 0.15 | 0,68908 |
| 2b. Dixon-Coles | vida media 1460 días, sigma 0.25 | 0,68913 |
| 2b. Dixon-Coles | vida media 730 días, sigma 0.4 | 0,68939 |
| 2b. Dixon-Coles | vida media 365 días, sigma 0.4 | 0,68953 |
| 2b. Dixon-Coles | vida media 1460 días, sigma 0.4 | 0,68985 |
| 2b. Dixon-Coles | vida media 180 días, sigma 0.4 | 0,69071 |
| 4. Gradient boosting | 4 hojas, 60 árboles, sobre el peldaño anterior | 0,68797 |
| 4. Gradient boosting | 4 hojas, 60 árboles, desde cero | 0,68827 |
| 4. Gradient boosting | 4 hojas, 150 árboles, sobre el peldaño anterior | 0,68829 |
| 4. Gradient boosting | 8 hojas, 60 árboles, sobre el peldaño anterior | 0,68830 |
| 4. Gradient boosting | 8 hojas, 60 árboles, desde cero | 0,68860 |
| 4. Gradient boosting | 4 hojas, 150 árboles, desde cero | 0,68863 |
| 4. Gradient boosting | 8 hojas, 150 árboles, sobre el peldaño anterior | 0,68912 |
| 4. Gradient boosting | 8 hojas, 150 árboles, desde cero | 0,68919 |

### Córners

| peldaño | configuración | log loss |
|---|---|---|
| 3. Poisson del total | vida media 365 días, sigma 0.1 | 0,68159 |
| 3. Poisson del total | vida media 365 días, sigma 0.05 | 0,68258 |
| 3. Poisson del total | vida media 730 días, sigma 0.1 | 0,68323 |
| 3. Poisson del total | vida media 730 días, sigma 0.05 | 0,68349 |
| 3. Poisson del total | vida media 365 días, sigma 0.2 | 0,68385 |
| 3. Poisson del total | vida media 730 días, sigma 0.2 | 0,68479 |
| 3. Poisson del total | vida media 1460 días, sigma 0.05 | 0,68518 |
| 3. Poisson del total | vida media 1460 días, sigma 0.1 | 0,68534 |
| 3. Poisson del total | vida media 1460 días, sigma 0.2 | 0,68666 |
| 3. Binomial negativa | vida media 365 días, sigma 0.1 | 0,68132 |
| 3. Binomial negativa | vida media 365 días, sigma 0.05 | 0,68257 |
| 3. Binomial negativa | vida media 730 días, sigma 0.1 | 0,68281 |
| 3. Binomial negativa | vida media 365 días, sigma 0.2 | 0,68316 |
| 3. Binomial negativa | vida media 730 días, sigma 0.05 | 0,68335 |
| 3. Binomial negativa | vida media 730 días, sigma 0.2 | 0,68403 |
| 3. Binomial negativa | vida media 1460 días, sigma 0.1 | 0,68472 |
| 3. Binomial negativa | vida media 1460 días, sigma 0.05 | 0,68482 |
| 3. Binomial negativa | vida media 1460 días, sigma 0.2 | 0,68575 |
| 4. Gradient boosting | 4 hojas, 60 árboles, sobre el peldaño anterior | 0,68113 |
| 4. Gradient boosting | 8 hojas, 60 árboles, sobre el peldaño anterior | 0,68177 |
| 4. Gradient boosting | 4 hojas, 150 árboles, sobre el peldaño anterior | 0,68209 |
| 4. Gradient boosting | 4 hojas, 60 árboles, desde cero | 0,68225 |
| 4. Gradient boosting | 4 hojas, 150 árboles, desde cero | 0,68270 |
| 4. Gradient boosting | 8 hojas, 60 árboles, desde cero | 0,68282 |
| 4. Gradient boosting | 8 hojas, 150 árboles, sobre el peldaño anterior | 0,68348 |
| 4. Gradient boosting | 8 hojas, 150 árboles, desde cero | 0,68414 |

### Tarjetas

| peldaño | configuración | log loss |
|---|---|---|
| 3. Poisson del total | vida media 365 días, sigma 0.2 | 0,68055 |
| 3. Poisson del total | vida media 365 días, sigma 0.1 | 0,68080 |
| 3. Poisson del total | vida media 730 días, sigma 0.1 | 0,68185 |
| 3. Poisson del total | vida media 730 días, sigma 0.2 | 0,68212 |
| 3. Poisson del total | vida media 1460 días, sigma 0.1 | 0,68303 |
| 3. Poisson del total | vida media 1460 días, sigma 0.2 | 0,68356 |
| 3. Poisson del total | vida media 730 días, sigma 0.05 | 0,68451 |
| 3. Poisson del total | vida media 365 días, sigma 0.05 | 0,68454 |
| 3. Poisson del total | vida media 1460 días, sigma 0.05 | 0,68468 |
| 3. Binomial negativa | vida media 365 días, sigma 0.2 | 0,68048 |
| 3. Binomial negativa | vida media 365 días, sigma 0.1 | 0,68094 |
| 3. Binomial negativa | vida media 730 días, sigma 0.1 | 0,68200 |
| 3. Binomial negativa | vida media 730 días, sigma 0.2 | 0,68211 |
| 3. Binomial negativa | vida media 1460 días, sigma 0.1 | 0,68317 |
| 3. Binomial negativa | vida media 1460 días, sigma 0.2 | 0,68359 |
| 3. Binomial negativa | vida media 730 días, sigma 0.05 | 0,68474 |
| 3. Binomial negativa | vida media 365 días, sigma 0.05 | 0,68475 |
| 3. Binomial negativa | vida media 1460 días, sigma 0.05 | 0,68489 |
| 4. Gradient boosting | 4 hojas, 150 árboles, sobre el peldaño anterior | 0,67147 |
| 4. Gradient boosting | 8 hojas, 60 árboles, sobre el peldaño anterior | 0,67170 |
| 4. Gradient boosting | 8 hojas, 150 árboles, sobre el peldaño anterior | 0,67187 |
| 4. Gradient boosting | 4 hojas, 150 árboles, desde cero | 0,67207 |
| 4. Gradient boosting | 8 hojas, 150 árboles, desde cero | 0,67211 |
| 4. Gradient boosting | 8 hojas, 60 árboles, desde cero | 0,67217 |
| 4. Gradient boosting | 4 hojas, 60 árboles, sobre el peldaño anterior | 0,67252 |
| 4. Gradient boosting | 4 hojas, 60 árboles, desde cero | 0,67331 |
