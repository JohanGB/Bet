# Protocolo: probabilidades de eventos en partidos de fútbol

**Estado: CERRADO.** Confirmado por el autor el 16-nov-2026 (sección 9). Todo cambio posterior
se anota en `docs/decisiones.md` con fecha y motivo; después del prerregistro (fase 6) no se
cambia nada. Las probabilidades describen incertidumbre; no son una recomendación de apuestas.

## 1. Qué se pronostica y cuándo

Unidad: un partido de liga de primera división. Ligas: Colombia (Primera A) y las cinco grandes
de Europa (Inglaterra, España, Italia, Alemania, Francia; pregunta 8). Cuenta el resultado de los
90 minutos más la adición; nunca prórroga ni penales.

| mercado | evento | salida del modelo |
|---|---|---|
| 1X2 | gana local, empate, gana visitante | 3 probabilidades que suman 1 |
| Más/menos goles | goles totales > 2,5 (principal); 1,5 y 3,5 (secundarias) | 1 probabilidad por línea |
| Ambos marcan | cada equipo anota al menos un gol | 1 probabilidad |
| Córners | córners totales por encima de la línea | distribución del conteo y probabilidad por línea |
| Tarjetas | tarjetas totales (amarilla = 1, roja = 1) por encima de la línea | igual que córners |

- Línea central de córners y tarjetas: la terminada en ,5 más cercana a la mediana de cada liga
  en desarrollo; secundarias, una arriba y una abajo. Se calculan una vez en la fase 1 y no se mueven.
- Cómo cuenta la fuente la segunda amarilla se documenta en la fase 0; se usa una sola convención.

**Momento del pronóstico (corte T):** las 23:59, hora local del partido, del día anterior.
- Entra solo lo que ya existía y estaba publicado antes de T: resultados y estadísticas de
  partidos terminados, calendario (fecha, localía, estadio y su altitud, días de descanso) y
  cuotas con fecha de recogida anterior a T.
- No entra: alineaciones, lesiones y noticias, clima, cuotas posteriores a T, nada del propio
  partido. El árbitro entra solo si la fase 0 comprueba que la designación se publica antes de T.
- Todos los partidos de un día usan la misma información. El pronóstico no se actualiza tras T.

## 2. Fuentes gratuitas candidatas

**Todas están «por verificar». No se asume que existan, que sigan en línea ni que cubran lo que
se espera.** La fase 0 comprueba para cada una: existencia, temporadas, variables, licencia o
términos de uso, y fecha de recogida de las cuotas.

| fuente (por verificar) | qué se espera encontrar | dudas a resolver |
|---|---|---|
| football-data.co.uk | CSV por liga y temporada en Europa: resultados, tiros, córners, tarjetas, árbitro en algunas ligas, cuotas 1X2 y más/menos 2,5 | cuándo se recoge cada cuota y cuáles son de cierre; si hay cuotas de ambos marcan, córners o tarjetas; si incluye a Colombia |
| openfootball (GitHub) | resultados y calendarios de dominio público | cobertura de Colombia; no trae córners ni tarjetas |
| football-data.org (plan gratis) | calendarios y resultados por API | qué ligas entran gratis; Colombia probablemente no |
| API-Football (plan gratis) | resultados y estadísticas, con ligas sudamericanas | cupo diario, temporadas permitidas, términos de uso |
| FBref, Understat | estadísticas por partido | si sus términos permiten descarga automática; cobertura actual |
| Dimayor (sitio oficial), Wikipedia, RSSSF | resultados de la liga colombiana | sin formato tabular; córners y tarjetas dudosos; licencia |
| Kaggle y repositorios de terceros | tablas ya armadas | procedencia y errores; solo si se rastrean a la fuente original |
| ClubElo | Elo histórico de clubes europeos | solo para contrastar nuestro Elo, nunca como insumo |
| APIs de cuotas (p. ej. The Odds API) | cuotas actuales | el histórico suele ser de pago |

- Solo fuentes gratuitas cuyos términos permitan el uso. Si un sitio prohíbe la descarga
  automática, no se usa (pregunta 3).
- Cada descarga se guarda intacta en `data/raw/` con fecha y SHA-256. No se reemplaza: una
  descarga nueva es un archivo nuevo.
- Una muestra de partidos se contrasta entre dos fuentes; las diferencias se cuentan y se publican.
- **Umbral de entrada por liga y mercado:** al menos 5 temporadas completas de desarrollo más las
  2 de prueba, con la variable presente en el 95 % de los partidos o más. Lo que no llegue queda
  fuera y se declara. Para tener pruebas confirmatorias, Colombia necesita 6 de desarrollo (las 3
  primeras solo entrenan y con 5 quedarían 2 para evaluar); con 5 queda solo descriptiva.
- **Colombia:** es probable que solo haya resultados (1X2, goles, ambos marcan) y que falten
  córners, tarjetas y cuotas históricas. Puede quedar parcial o fuera del todo (pregunta 2).

## 3. Fugas de información

Hay fuga cuando el modelo usa algo que no se sabía en T. Cada regla tiene una prueba automática
(fase 2) que debe fallar si alguien la rompe.

| riesgo | regla |
|---|---|
| Cuotas de cierre | Nunca son insumo: ya incluyen alineaciones y noticias. Solo sirven como referencia descriptiva (sección 5) |
| Cuotas de apertura o previas | Insumo válido solo si su fecha de recogida es anterior a T. Para ser rival, además, no más de 48 h antes del inicio del partido (sección 5). Si la fuente no da fecha, o la cuota es más vieja, se declara y pasa a ser solo referencia descriptiva |
| Alineaciones, lesiones, sanciones | Fuera. Se pueden usar minutos o tarjetas acumuladas de partidos anteriores a T |
| Estadísticas del propio partido | Tiros, córners, tarjetas, posesión y xG del partido son resultado, no insumo. Solo entran rezagadas, de partidos ya terminados |
| Agregados de temporada | Prohibidos la posición final, los puntos finales y los promedios de la temporada completa. Solo acumulados hasta T |
| Orden de los partidos | Se ordena por fecha real de juego, no por número de jornada (hay aplazados) |
| Cambio de temporada | Las valoraciones se heredan con regresión a la media; el porcentaje se elige en desarrollo. Nada de la temporada nueva se usa antes de jugarse |
| Ascensos | Equipo sin historia: valoración inicial = promedio de los ascendidos de temporadas anteriores, calculado solo con el pasado. No se usa su desempeño posterior |
| Descensos | Los equipos descendidos se conservan en la tabla; quitarlos sesga la muestra hacia los que sobrevivieron |
| Identidad de equipos | Tabla única de nombres: cambios de nombre, de ciudad o de ficha (frecuentes en Colombia) no crean ni borran historia por error |
| Ajustes globales | Escalados, codificaciones, calibración y ponderación temporal se estiman solo con datos anteriores a cada origen |
| Hiperparámetros | Se eligen solo con desarrollo. Las temporadas de prueba no participan en ninguna decisión |
| Revisiones de la fuente | Se trabaja sobre la copia con hash; si la fuente corrige datos, no se mezcla con lo ya usado |
| Muestra desigual | Todos los modelos se comparan sobre los mismos partidos; contra el mercado, solo los que tienen cuota válida como rival |
| Formato colombiano | Dos torneos por año, cuadrangulares y final, descenso por promedio (por verificar por temporada). Los partidos de fase final se marcan y se reportan aparte |
| Temporadas sin público | 2019-20 y 2020-21 se marcan como episodio; no se excluyen |

## 4. Escalera de modelos

Se sube un peldaño a la vez; uno más complejo solo avanza si supera al anterior (sección 5).

| peldaño | modelo | mercados |
|---|---|---|
| B0 | Frecuencias históricas de la liga, ventana expansiva | todos |
| B1 | Probabilidades implícitas de las cuotas previas a T, sin margen | donde haya cuotas (se espera 1X2 y más/menos 2,5; por verificar) |
| 1 | Elo con ventaja de local y regresión logística ordenada sobre la diferencia de valoración | 1X2 |
| 2a | Poisson independiente con ataque, defensa y localía | 1X2, goles, ambos marcan |
| 2b | Dixon-Coles: corrección de marcadores bajos y ponderación temporal exponencial | 1X2, goles, ambos marcan |
| 3 | Binomial negativa con efectos a favor y en contra por equipo, localía y ponderación temporal | córners, tarjetas |
| 4 | Gradient boosting (LightGBM) con calibración posterior | todos |

- **Margen (B1):** normalización proporcional. Método de Shin como análisis de sensibilidad.
- **Elo:** K, ventaja de local y ajuste por diferencia de goles salen de una rejilla cerrada.
- **Dixon-Coles:** las probabilidades de 1X2, goles y ambos marcan salen de la misma matriz de
  marcadores. La vida media de la ponderación sale de una rejilla cerrada.
- **Binomial negativa:** se compara primero contra Poisson; si no hay sobredispersión, queda
  Poisson. El árbitro entra en tarjetas solo si pasa la regla de la sección 1.
- **Gradient boosting:** dos variantes declaradas, sin cuotas y con cuotas previas a T. Insumos:
  valoraciones de los peldaños anteriores, promedios móviles rezagados, descanso, altitud. La
  variante con cuotas se reporta aparte: no puede presentarse como independiente del mercado.
- **Presupuesto:** máximo 20 configuraciones por peldaño y mercado, escritas en
  `docs/decisiones.md` antes de correr. Se reportan todas, no solo la ganadora.

## 5. Evaluación

**Métricas (menor es mejor):**
- Log loss: pérdida principal en todos los mercados.
- Brier (multiclase en 1X2) y RPS para 1X2, que respeta el orden local–empate–visitante.
- Córners y tarjetas: log loss en la línea central (principal); líneas secundarias y log loss del
  conteo completo (descriptivas).
- Diagramas de fiabilidad: 10 tramos de igual ancho, banda por remuestreo de fechas; los tramos
  con menos de 50 casos se muestran sin veredicto.
- Pendiente de calibración: por cada clase, regresión logística de «ocurrió o no» (esa clase
  contra el resto) sobre el logit de la probabilidad pronosticada, con intercepto y con todos los
  pronósticos de desarrollo del mercado en su familia (Europa o Colombia). Lo ideal es 1.
- Todo se desglosa por liga, por temporada, fase final y temporadas sin público.

**Comparación entre modelos y contra el mercado:**
- Diebold-Mariano unilateral sobre la diferencia de log loss promediada por fecha calendario
  (los partidos del mismo día no son independientes). Varianza HAC de Bartlett con
  ⌊4(n/100)^(2/9)⌋ rezagos y corrección de Harvey-Leybourne-Newbold.
- **Rival (B1 o B0):** se fija en la fase 0, por mercado y liga, antes de ver ningún resultado de
  modelos; queda en `docs/fase0_datos.md` y no cambia. B1 solo es rival si la fuente da la fecha
  de recogida y el 95 % de los partidos o más tiene una cuota recogida antes de T y a no más de
  48 h del inicio. La prueba europea de un mercado usa B1 solo si lo es en sus cinco ligas.
- Una cuota más vieja no vio resultados que el modelo sí vio; «ganarle» sería un artefacto. Es
  referencia descriptiva, como las de cierre (que saben cosas que el modelo no puede saber): se
  publica la distancia, sin veredicto.
- Si el rival es B0, el titular dice «supera las frecuencias; no se comparó con el mercado».
- **Dos familias confirmatorias separadas**, cada una con Holm y α = 0,05. Europa: una prueba por
  mercado con las cinco ligas juntas (5 pruebas); es el titular del proyecto. Colombia: hasta 5,
  solo si pasa el umbral de la sección 2; se reporta aparte. Liga por liga, todo es descriptivo.
- **Éxito** = log loss medio menor que el del rival **y** p ajustado < 0,05. Cualquier otro
  resultado es «no confirmado». No hay casi-aciertos: p = 0,051 es no confirmado.
- El tamaño de la mejora se publica siempre al lado del veredicto.

**Criterio de descarte (fijado aquí, antes de correr nada; se aplica en desarrollo):**
1. **No supera la base:** log loss medio mayor o igual que B0, o Diebold-Mariano con p ≥ 0,05
   (Holm dentro del mercado). Descartado en ese mercado.
2. **Complejidad que no paga:** un peldaño que no supera al anterior con la misma prueba no
   avanza; sigue el más simple.
3. **Mal calibrado:** pendiente de calibración fuera de 0,8–1,2 en alguna clase que haya
   ocurrido en 500 partidos de desarrollo o más. Descartado aunque gane en log loss. Con menos
   casos (típico del empate en muestras cortas) la pendiente se reporta sin veredicto.
4. **Frágil:** falla al estimar en más del 5 % de los orígenes.
5. **Mercado sin modelo:** si ningún peldaño supera a B0 en un mercado, se declara «sin modelo
   útil» y a la prueba final van solo las bases.
6. **Muestra corta:** una liga y mercado con menos de 500 partidos en la prueba final es solo
   descriptiva.

## 6. Partición por temporadas, prerregistro y candado

- **Temporada:** Europa, de agosto a mayo; Colombia, el año calendario (Apertura y Finalización).
- **Prueba final reservada:** las 2 últimas temporadas completas al cerrar la fase 1. Hoy serían
  2024-25 y 2025-26 en Europa; en Colombia, 2025 y 2026 solo si 2026 ya terminó (si no, 2024 y
  2025). La temporada en curso no se usa en nada.
- **Desarrollo:** todo lo anterior, con origen móvil y ventana expansiva. Las 3 primeras
  temporadas solo entrenan. Después, cada partido se pronostica con datos anteriores a su T; los
  parámetros se vuelven a estimar cada semana y las valoraciones se actualizan tras cada fecha.
- La rejilla se compara con el promedio de todos los orígenes de desarrollo. La cifra de
  desarrollo del ganador es optimista y el reporte lo dirá así.
- **Candado de partición (desde la fase 1):** la función de carga de desarrollo corta por fecha y
  hay una prueba que lo comprueba. De las temporadas de prueba solo se cuentan filas y vacíos
  (para el umbral de la sección 2); no se grafican ni se resumen sus resultados.
- **Declaración:** los resultados de esas dos temporadas son públicos y el autor y los modelos de
  IA que escriben el código ya los conocen. No es una muestra ciega. Lo que nadie ha visto es
  cómo les va a los modelos en ella.

**Prerregistro y candado por hash** (mismo mecanismo que `laboratorio-escenarios`):
- `docs/prerregistro.md` fija: lista cerrada de modelos e hiperparámetros, campeón y rival por
  mercado, hipótesis, métricas, semilla y lo que se publica pase lo que pase.
- Se fecha con un commit y la etiqueta de git `prerregistro-final`. Sin la etiqueta, el comando
  de la prueba final no corre.
- Hashes de código (`src/`), entorno (versiones de Python y bibliotecas) y cada archivo de datos.
  Si cambia un byte, el comando no carga los datos. No se actualizan datos ni bibliotecas entre
  el prerregistro y la corrida.
- Antes de leer los datos se escribe `runs/prueba_final/INICIADA.json`; al terminar,
  `HECHO.json` con el SHA-256 de cada resultado. Mientras exista, el comando no repite y no tiene
  opción de forzar. No imprime cifras mientras corre.
- **Una sola corrida, publicada completa, con éxitos y fracasos.** Si se cae por un error de
  programa: no se abre ningún resultado parcial, se corrige, se documenta como adenda con hash
  nuevo y etiqueta nueva (`prerregistro-adenda-1`), y la etiqueta original no se mueve.
- Todo cálculo posterior se titula «análisis posterior (no confirmatorio)».

## 7. Qué no se promete

- **No es asesoría de apuestas.** No se recomienda apostar ni se calculan ganancias o estrategias.
- **No se promete superar al mercado.** Las cuotas resumen mucha información y suelen ser
  difíciles de superar; el resultado esperado contra B1 es «no confirmado». Quedar cerca del
  mercado con datos públicos ya es un resultado válido y se publica como tal.
- No se promete cubrir la liga colombiana ni todos los mercados: depende de la fase 0.
- No se promete acertar partidos sueltos. Una probabilidad del 60 % falla 4 de cada 10 veces
  aunque esté bien calculada; lo que se evalúa es el conjunto.
- No hay pronóstico en vivo, ni por jugador, ni de copas o selecciones.
- Un «no confirmado» no prueba que el modelo sea inútil; solo que no hay evidencia suficiente.

## 8. Fases

Cada fase termina con sus pruebas en verde y `docs/estado.md` actualizado. No se empieza una
fase sin cerrar la anterior. Modelo sugerido: opus o sonnet; ninguna fase usa fable.

| fase | qué se hace | terminado cuando | modelo |
|---|---|---|---|
| 0. Fuentes | Verificar cada fuente de la sección 2 y descargar copias con hash | Existe `docs/fase0_datos.md` con cobertura por liga, temporada y variable; términos de uso leídos; decisión «entra / no entra» y rival (B1 o B0) por liga y mercado; ninguna fuente sigue «por verificar» | sonnet |
| 1. Datos y partición | Tabla única de partidos, identidad de equipos, corte T, líneas, semilla, candado de partición | Las pruebas demuestran que la carga de desarrollo no devuelve ni un partido de prueba; conteos cuadran con la fase 0 | sonnet |
| 2. Fugas y evaluación | Pruebas automáticas de cada fila de la sección 3; métricas, Diebold-Mariano y diagramas | Cada prueba de fuga falla ante una fuga sembrada a propósito; las métricas coinciden con casos calculados a mano | opus |
| 3. Bases y Elo | B0, B1 y peldaño 1 en desarrollo | Tabla de desarrollo por mercado y liga; rejilla completa reportada | sonnet |
| 4. Conteos | Poisson, Dixon-Coles y binomial negativa | Recuperan parámetros conocidos en datos simulados; tabla de desarrollo y descartes aplicados | opus |
| 5. Gradient boosting | Dos variantes y calibración | Pasan las pruebas de fuga de la fase 2; tabla de desarrollo y descartes aplicados | sonnet |
| 6. Prerregistro | Reporte de desarrollo, campeones, hipótesis y candado | Preguntas respondidas por el autor; commit y etiqueta `prerregistro-final`; la verificación de hashes pasa | opus |
| 7. Prueba final | Correr el comando una vez y publicar | Existen `reports/prueba_final.md` y `HECHO.json`, ambos en git. Si hay un fallo de programa, la adenda la redacta opus | sonnet |

## 9. Preguntas al autor y sus respuestas

Respondidas el 16-nov-2026: **sí a las ocho** (la 7, con dos familias de Holm). Ajustes pedidos
al cerrar, ya en el texto: tope de 48 h, rival en fase 0, calibración y 6 temporadas en Colombia.

1. **Pronóstico el día anterior.** ¿Aceptas que cada pronóstico quede fijo la noche anterior al
   partido, sin alineaciones? Ejemplo: Millonarios–Nacional se juega el domingo; el pronóstico
   se cierra el sábado a las 23:59. Si el domingo se sabe que el goleador no juega, no se cambia.
2. **Colombia incompleta.** ¿Aceptas que la liga colombiana quede parcial, o fuera, si no hay
   datos gratuitos suficientes? Ejemplo: si solo aparecen marcadores, para Colombia habría 1X2,
   goles y ambos marcan, y córners y tarjetas solo para Europa.
3. **Solo fuentes permitidas.** ¿Aceptas no usar sitios que prohíben la descarga automática,
   aunque tengan el dato? Ejemplo: una página tiene los córners de Colombia pero sus términos
   prohíben copiarlos con un programa; ese dato no entra.
4. **Una sola prueba final.** ¿Aceptas que las dos últimas temporadas se evalúen una única vez y
   se publique aunque salga mal? Ejemplo: si Dixon-Coles queda peor que las frecuencias simples,
   el reporte dice «no confirmado» y no se prueba otro ajuste para arreglarlo.
5. **Perder contra el mercado es un resultado.** ¿Aceptas que lo esperado sea no superar a las
   cuotas? Ejemplo: la casa da 50 % al local y el modelo 47 %; si en 1.500 partidos la casa se
   equivoca menos, el reporte dirá «no supera al mercado» y el proyecto termina bien igual.
6. **Sin cuentas de plata.** ¿Aceptas que no se calcule cuánto se habría ganado o perdido
   apostando? Ejemplo: el reporte dirá «cuando el modelo dijo 55 %, ocurrió 54 de cada 100
   veces», pero no «con 10.000 pesos por partido habrías ganado tanto».
7. **Pocas pruebas, no una por liga.** ¿Aceptas un veredicto por mercado con las ligas europeas
   juntas? Ejemplo: una respuesta para «1X2 en Europa» en vez de cinco; con muchas pruebas
   sueltas, alguna liga «ganaría» por pura suerte.
8. **Cuáles ligas europeas.** ¿«Principales ligas europeas» son solo las primeras divisiones de
   Inglaterra, España, Italia, Alemania y Francia? Ejemplo: Premier League sí; la segunda
   división inglesa, la liga de Portugal y la Champions no.
