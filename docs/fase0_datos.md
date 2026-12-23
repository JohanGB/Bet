# Fase 0: fuentes, cobertura y rival

Revisado el 23-dic-2026. Las tablas salen de `python -m fase0.cobertura` y `python -m fase0.contraste`
sobre las copias de `data/raw/`, cada una con su SHA-256 y su enlace de origen en
`data/raw/manifiesto.json`. De 2024-25 y 2025-26 solo se contaron filas y vacíos.

## Decisión

| | 1X2 | más/menos goles | ambos marcan | córners | tarjetas |
|---|---|---|---|---|---|
| Inglaterra, España, Italia, Alemania, Francia | entra, rival B0 | entra, rival B0 | entra, rival B0 | entra, rival B0 | entra, rival B0 |
| Colombia | pendiente, rival B0 | pendiente, rival B0 | pendiente, rival B0 | no entra | no entra |

- **El rival es B0 (las frecuencias de la liga) en todo.** Ninguna liga llega al 95 % de cuotas
  válidas (ver abajo). El titular del proyecto dirá «supera las frecuencias; no se comparó con el
  mercado», o que no las supera.
- **Colombia** tiene fuente con permiso de copia, pero falta bajarla y contar. La regla queda fijada
  antes de verla: entra si hay 6 temporadas de desarrollo y las 2 de prueba con el 95 % de los
  marcadores; con 5 de desarrollo queda descriptiva; si falta una de prueba, no entra.
- **El árbitro no entra** en ningún modelo: solo Inglaterra lo trae completo y no se comprobó que la
  designación se publique antes de T.

## Cobertura en Europa

Temporadas con la variable en el 95 % de los partidos o más: desarrollo (2006-07 a 2023-24, 18) +
prueba (2024-25 y 2025-26, 2). El mínimo era 5 + 2.

| liga | partidos de desarrollo | goles | tiros | córners | tarjetas | árbitro | partidos de prueba |
|---|---|---|---|---|---|---|---|
| Inglaterra | 6.840 | 18 + 2 | 18 + 2 | 18 + 2 | 18 + 2 | 18 + 2 | 760 |
| España | 6.840 | 18 + 2 | 18 + 2 | 18 + 2 | 18 + 2 | 0 + 0 | 760 |
| Italia | 6.840 | 18 + 2 | 18 + 2 | 18 + 2 | 18 + 2 | 1 + 0 | 760 |
| Alemania | 5.508 | 18 + 2 | 18 + 2 | 18 + 2 | 18 + 2 | 0 + 0 | 612 |
| Francia | 6.665 | 18 + 2 | 18 + 2 | 18 + 2 | 18 + 2 | 0 + 0 | 612 |

- El desarrollo empieza en 2006-07 porque es la primera temporada con todo en las cinco ligas: en
  2005-06 Francia no trae córners.
- Francia 2019-20 tiene 279 partidos: la liga se terminó antes de tiempo por la pandemia. Se queda,
  marcada como episodio, según el protocolo.

## Por qué las cuotas no sirven como rival

La fuente (football-data.co.uk) no da fecha de recogida por partido. Sus notas dicen que recoge el
viernes por la tarde las del fin de semana y el martes por la tarde las de entre semana. Con el corte
T a las 23:59 del día anterior:

- viernes y martes: la cuota se recoge **después** de T;
- lunes: han pasado más de 48 h desde el viernes.

| liga | viernes | martes | lunes | cuota no válida | cuota válida, como máximo |
|---|---|---|---|---|---|
| Inglaterra | 1,6 % | 5,2 % | 5,6 % | 12,4 % | 87,6 % |
| España | 5,3 % | 2,5 % | 5,5 % | 13,3 % | 86,7 % |
| Italia | 2,6 % | 1,6 % | 4,7 % | 8,9 % | 91,1 % |
| Alemania | 9,2 % | 2,5 % | 0,4 % | 12,0 % | 88,0 % |
| Francia | 6,3 % | 1,4 % | 0,3 % | 7,9 % | 92,1 % |

Es el cálculo más favorable: da por buenos todos los demás días, incluido el domingo por la noche.
Aun así nadie llega al 95 %. Las cuotas quedarían solo como referencia descriptiva y hoy no están
descargadas; agregarlas no cambia el rival.

## Contraste entre dos fuentes

Marcadores y fechas contra openfootball, temporadas 2014-15 a 2023-24.

| liga | partidos | en las dos | marcador distinto | fecha distinta |
|---|---|---|---|---|
| Inglaterra | 3.800 | 3.800 | 0 | 0 |
| España | 3.800 | 3.800 | 0 | 0 |
| Italia | 3.800 | 3.800 | 1 | 0 |
| Alemania | 3.060 | 3.060 | 0 | 0 |
| Francia | 3.625 | 3.625 | 1 | 0 |

- Verona–Roma, 19-sep-2020: 0-0 en la cancha; openfootball trae el 3-0 asignado después.
- Bastia–Lyon, 16-abr-2017: una fuente trae el 0-3 asignado y la otra 0-0; no tiene estadísticas.

Coincidir no prueba que las dos fuentes sean independientes: no se sabe si alguna copió de la otra.
Los córners y las tarjetas no se pudieron contrastar, porque openfootball no los trae.

## Fuentes, una por una

| fuente | existe | qué se comprobó | términos | decisión |
|---|---|---|---|---|
| [datasets/football-datasets](https://github.com/datasets/football-datasets) (copia de football-data.co.uk) | sí | cinco ligas desde 1993-94; goles, tiros, córners, tarjetas; sin cuotas | el repositorio declara dominio público (PDDL 1.0) | **entra**: fuente principal |
| [football-data.co.uk](https://www.football-data.co.uk/) directa | sí | es el origen de la anterior; añade cuotas previas y de cierre | su [aviso legal](https://www.football-data.co.uk/disclaimer.php) no habla de copia ni de descarga automática | no hace falta: las cuotas no son rival |
| [openfootball](https://github.com/openfootball) | sí | cinco ligas; Colombia 2023, 2024 y 167 partidos de 2025 | dominio público | **entra** solo para contrastar |
| [RSSSF](https://rsssf.org/tablesc/col2022.html) | sí | Colombia fecha por fecha con marcador; se vieron páginas de 2018, 2019 y 2021 a 2026 | permite copiar citando a los autores | **candidata** para Colombia; falta descargarla |
| football-data.org (gratis) | sí | 12 competiciones; no agrega nada a lo que ya hay | requiere cuenta | no entra |
| API-Football (gratis) | sí | 100 consultas al día; según terceros, solo temporadas 2022 a 2024 | prohíbe revender los datos | no entra: 3 temporadas no alcanzan |
| FBref | sí | perdió las estadísticas avanzadas | [prohíbe](https://www.sports-reference.com/data_use.html) usar sus datos para entrenar modelos de predicción | no entra |
| Understat | sí | xG de las ligas grandes, que no se usa | no se encontraron términos que permitan la descarga | no entra |
| Dimayor | sí | informes en PDF de Stats Perform, con derechos reservados | no permite el uso | no entra |
| Wikipedia | sí | no se necesita si RSSSF funciona | CC BY-SA | no entra |
| Kaggle | — | no se halló una tabla de Colombia rastreable a su origen | — | no entra |
| ClubElo | — | no se consultó: solo servía para contrastar el Elo propio | — | no entra |
| The Odds API | sí | el histórico es [de pago](https://the-odds-api.com/historical-odds-data/) | — | no entra |

## Lo que no se pudo comprobar

- Las notas de football-data.co.uk (horario de las cuotas y forma de contar amarillas) se leyeron en
  una [copia de terceros](https://alexandrugris.github.io/assets/data_explanation.txt), no en el
  sitio original.
- No se comprobó partido por partido que football-datasets sea fiel a football-data.co.uk.
- La página de Colombia 2025 que se vio estaba actualizada a julio de 2025, sin el Finalización. Si
  sigue así, 2025 no está completa y Colombia no puede entrar con esa temporada de prueba.
- Resultados asignados en escritorio distintos de los anotados en `docs/decisiones.md` pueden haber
  pasado inadvertidos si las dos fuentes traen el mismo marcador.
