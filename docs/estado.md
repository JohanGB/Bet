# Estado

**Fases 0 a 5 cerradas. Fase 6 lista para aprobación del autor.** 23-dic-2026.

- Desarrollo: 32.691 partidos, cinco ligas. 2024-25 y 2025-26 siguen cerradas con candado.
- Campeones: 1X2, goles y tarjetas, gradient boosting; ambos marcan, Dixon-Coles; córners, binomial negativa.
- Mejora del log loss frente a B0 en desarrollo: 8,0 %, 1,8 %, 2,8 %, 0,5 % y 1,6 % (en ese orden).
- `docs/prerregistro.md` y `config/sello.json` listos. El comando de la prueba final está ensayado con
  temporadas de desarrollo.
- Pruebas: 135 en verde.

**Falta:** que el autor apruebe creando la etiqueta `prerregistro-final` en `main`. Después, fase 7:
`pip install -r requirements-final.txt` y `python -m futbol.prueba_final`, una sola vez.
Si algo sellado cambia antes de aprobar: `python -m futbol.sello preparar`.
