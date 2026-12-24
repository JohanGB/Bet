# Football match probabilities

[Español](README.md) · **English** · [Portfolio page](https://johangb.github.io/en/projects/futbol.html)

[![tests](https://github.com/JohanGB/futbol/actions/workflows/pruebas.yml/badge.svg)](https://github.com/JohanGB/futbol/actions/workflows/pruebas.yml) [![forecasts](https://github.com/JohanGB/futbol/actions/workflows/pronosticos.yml/badge.svg)](https://github.com/JohanGB/futbol/actions/workflows/pronosticos.yml)

**[See the forecasts for the coming matches](https://johangb.github.io/demo/futbol.html?en)**

![The story of the project: what it is, how it works and where it got to](docs/historia.en.png)

A predictive model for the top divisions of England, Spain, Italy, Germany and France. It gives the probability of who
wins, of more than 2.5 goals, of both teams scoring, and of corners and cards. **Not betting advice.**

## What it forecasts today

Twice a week, a [scheduled job](.github/workflows/pronosticos.yml) fetches fixtures and scores, forecasts each team's
next match and grades the ones already played:

- [`reports/pronosticos.md`](reports/pronosticos.md): the forecasts and how they are doing (in Spanish).
- [`pronosticos/registro.csv`](pronosticos/registro.csv): every forecast, with the date it was made and how recent the
  results were. From match day on the row does not change; the git history proves it.

It uses the very models that went through the final test, protected by their SHA-256 fingerprints: if anything in them
changes, it does not run.

**Main limit: the data arrives late.** The open source for the current season has goals only and, as of 24 Dec 2026, results
up to 20 Sep 2026. Measured on 443 matches from ten seasons with that same delay
([`analisis/retraso.py`](analisis/retraso.py)): on who wins, the advantage over the frequencies only falls from 9.8 % to
9.0 %; on more than 2.5 goals it falls from 1.7 % to 0.5 % and can no longer be told apart from them. Forecasts are redone, up to the day before the match, as soon as new results arrive.
Corners and cards are not forecast live, because that source would not allow them to be graded.

## Final test result

On 3,504 matches from 2024-25 and 2025-26 that the models had not used, with the plan fixed beforehand and a single run:

| market | improvement over league frequencies | verdict |
|---|---|---|
| Who wins (1X2) | 8.5 % | beats the frequencies |
| Cards | 6.1 % | beats the frequencies |
| Corners | 2.0 % | beats the frequencies |
| Over/under 2.5 goals | 1.8 % | beats the frequencies |
| Both teams score | 0.6 % | not confirmed |

The improvement is in log loss. There was no comparison with the betting market. A
[later analysis](reports/analisis_posterior.md) shows that about half of the gain in cards comes from using recent data,
and that for corners it cannot be told apart from just using last year's frequencies.

On the 250 matches already played in 2026-27, rebuilt with what was known before each one, the model was also ahead on
who wins (0.978 against 1.076). That is a replay, not a formal test.

## How it is built

1. A single match table and a cut-off: each forecast uses only what was known the day before.
2. A ladder of models, from simple to complex: frequencies, Elo, Poisson, Dixon-Coles, negative binomial and calibrated
   gradient boosting. A more complex one only moves up if it beats the previous one significantly.
3. A leak detector, tested with nine leaks planted on purpose: it catches them all.
4. Preregistration, a seal with fingerprints and a single final test.

The full documents (protocol, decisions, reports) are in Spanish; the [Spanish README](README.md) links to all of them.

## Running it

```
pip install -r requirements-final.txt pytest        # Python 3.13
python -m pytest -q
PYTHONPATH=src python -m pronosticos.correr         # about 12 minutes when there is something new
```

## Licence and data

Code under the [MIT](LICENSE) licence. Data: [football-datasets](https://github.com/datasets/football-datasets) (PDDL 1.0,
originally from football-data.co.uk) and [openfootball](https://github.com/openfootball) (public domain). The Colombian
pages in `data/raw/rsssf/` belong to their authors and to [RSSSF](https://rsssf.org/), which allows copying them with credit.
