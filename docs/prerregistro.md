# Prerregistro de la prueba final

**Este plan rige desde que exista la etiqueta de git `prerregistro-final`.** Mientras no exista, es una propuesta:
el autor todavía puede cambiarla y el programa se niega a abrir las temporadas reservadas.

## Qué se prueba

Si los modelos escogidos en desarrollo superan a las frecuencias históricas de cada liga (B0) en partidos que
no usaron: **2024-25 y 2025-26**, cinco ligas, 3.504 partidos. Los resultados de esas temporadas son públicos y
quien escribe el código los puede conocer: no es una muestra ciega. Lo que nadie ha visto es cómo les va a
estos modelos en ella.

## Campeones y rival

Fijados en `config/campeones.json`. El rival es B0 en los cinco mercados (`docs/fase0_datos.md`).

| mercado | campeón | configuración |
|---|---|---|
| Quién gana (1X2) | Gradient boosting | 4 hojas, 60 árboles, sobre Dixon-Coles |
| Más/menos 2,5 goles | Gradient boosting | 4 hojas, 60 árboles, sobre Dixon-Coles |
| Ambos marcan | Dixon-Coles | vida media 730 días, sigma 0,15 |
| Córners | Binomial negativa | vida media 365 días, sigma 0,10 |
| Tarjetas | Gradient boosting | 4 hojas, 150 árboles, sobre Poisson |

Todos siguen con origen móvil durante la prueba: cada lunes se reestiman con lo ya jugado, incluidos los
partidos anteriores de la propia prueba. Nadie cambia de configuración.

## Hipótesis y regla de decisión

Una hipótesis por mercado, con las cinco ligas juntas: el log loss medio del campeón es menor que el de B0.

- Prueba de Diebold-Mariano unilateral sobre la diferencia promediada por fecha, con varianza HAC de Bartlett
  y corrección de Harvey-Leybourne-Newbold.
- Holm entre los cinco mercados, α = 0,05.
- **Éxito** = log loss menor **y** p ajustado < 0,05. Todo lo demás es «no confirmado», incluido p = 0,051.
- Si hay éxito, el titular dice «supera las frecuencias; no se comparó con el mercado».

## Qué se espera

El mismo veredicto, repetido en los 14 pares de temporadas seguidas de desarrollo
(`python -m futbol.expectativa`):

| mercado | pares en que se confirmó | mejora: mínima, mediana y máxima |
|---|---|---|
| Quién gana (1X2) | 14 de 14 | 4,9 % · 8,5 % · 10,0 % |
| Más/menos 2,5 goles | 13 de 14 | 0,8 % · 1,8 % · 2,8 % |
| Ambos marcan | 4 de 14 | 0,1 % · 0,4 % · 0,8 % |
| Córners | 10 de 14 | 0,6 % · 1,6 % · 2,2 % |
| Tarjetas | 14 de 14 | 1,8 % · 2,6 % · 3,7 % |

Son cifras optimistas, porque los campeones se escogieron con esas temporadas. **Lo más probable es que «ambos
marcan» quede «no confirmado»**, y eso no obligaría a buscar otro modelo.

## Qué se publica, pase lo que pase

- Los cinco veredictos, con el tamaño de la mejora al lado.
- Brier, RPS (en 1X2) y pendiente de calibración de cada campeón.
- Descriptivo y sin veredicto: resultados por liga y por temporada, líneas secundarias y conteo completo.
- Los pronósticos partido por partido.

Todo cálculo posterior se titulará «análisis posterior (no confirmatorio)».

## Cómo se corre

1. `config/sello.json` guarda el SHA-256 del código, los datos, la configuración y este documento, y las
   versiones de Python y de las bibliotecas (`requirements-final.txt`). Semilla: 20261223.
2. El autor aprueba creando la etiqueta `prerregistro-final` sobre el commit de `main` que contiene ese sello.
3. `python -m futbol.prueba_final` comprueba todo, escribe `INICIADA.json`, corre sin mostrar cifras y termina
   con `HECHO.json`. No se repite y no tiene opción de forzar.
4. Si se cae por un error de programa, no se mira ningún resultado parcial: se corrige, se documenta como adenda
   y se crea otra etiqueta (`prerregistro-adenda-1`).

## Lo que esta prueba no responde

- Si el modelo le gana a las casas de apuestas. No hay cuotas gratuitas con fecha válida.
- Cuánto se ganaría o perdería apostando. No es asesoría de apuestas.
- Nada sobre la liga colombiana, que quedó fuera por falta de datos.
